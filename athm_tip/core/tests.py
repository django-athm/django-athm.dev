import json
from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

import httpx
from django.core import mail
from django.test import Client, TransactionTestCase, override_settings
from django_athm.models import Payment
from django_athm.services import PaymentService


@override_settings(
    DJANGO_ATHM_PUBLIC_TOKEN="demo",
    DJANGO_ATHM_PRIVATE_TOKEN="demo",
    STORAGES={
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        }
    },
)
class TipReceiptTests(TransactionTestCase):
    def test_only_the_checkout_session_can_view_the_receipt(self):
        order = str(uuid4())
        reply = httpx.Response(
            200,
            json={
                "status": "success",
                "data": {"ecommerceId": order, "auth_token": "test"},
            },
        )
        with override_settings(DJANGO_ATHM_PRIVATE_TOKEN=None):
            self.assertNotContains(self.client.get("/en/"), "data-athm-checkout")
        html = self.client.get("/en/").content.decode()
        checkout = html.split('data-athm-checkout="')[1].split('"')[0]
        payload = {"checkout": checkout, "phone_number": "7875551234"}

        def initiate(body):
            return self.client.post(
                "/athm/api/initiate/", body, content_type="application/json"
            )

        with patch.object(httpx.Client, "send", return_value=reply) as send:
            self.assertEqual(initiate({**payload, "total": "1"}).status_code, 400)
            response = initiate(payload)
            self.assertEqual(initiate(payload).status_code, 409)
            send.assert_called_once()
            self.assertEqual(
                json.loads(send.call_args.args[0].content)["total"], "3.00"
            )
        self.assertEqual(response.json()["ecommerce_id"], order)
        url = "/en/thank-you/?reference_number=tip"
        self.assertEqual(self.client.get(url).status_code, 404)

        event = {
            "ecommerceId": order,
            "referenceNumber": "tip",
            "transactionType": "ECOMMERCE",
            "status": "COMPLETED",
            "total": 3,
            "fee": 0.07,
            "netAmount": 2.93,
            "email": "payer@example.org",
            "date": "2026-01-01 12:00:00.0",
        }
        paid = httpx.Response(
            200,
            json={
                "status": "success",
                "data": {**event, "ecommerceStatus": "COMPLETED"},
            },
        )
        ledger = httpx.Response(200, json=[{**event, "totalRefundedAmount": 0}])
        with patch.object(httpx.Client, "send", side_effect=[paid, paid, ledger]):
            self.client.get("/athm/api/status/", {"ecommerce_id": order})
            local_receipt = self.client.get(url)
            self.assertContains(local_receipt, "2.93")
            self.assertContains(local_receipt, "has not received a verified webhook")
            self.assertNotContains(local_receipt, "analytics.kuribosoft.com")
            localhost = self.client.get(url, HTTP_HOST="127.0.0.1:8000")
            self.assertContains(localhost, "cannot deliver webhooks to localhost")
            self.assertEqual(len(mail.outbox), 0)
            for _ in range(2):
                response = Client().post(
                    "/athm/webhook/", event, content_type="application/json"
                )
                self.assertEqual(response.status_code, 200)

        receipt = self.client.get(url)
        self.assertContains(receipt, "2.93")
        self.assertContains(receipt, "Django verified the webhook")
        self.assertNotContains(receipt, event["email"])
        self.assertIn("no-store", receipt.headers["Cache-Control"])
        self.assertEqual(Client().get(url).status_code, 404)
        self.assertEqual(len(mail.outbox), 1)
        self.assertNotIn(event["email"], mail.outbox[0].body)
        self.assertIn(order, mail.outbox[0].body)

        for amount, title, balance in [
            (1, "Partial refund", "$2.00"),
            (2, "Payment refunded", "$0.00"),
        ]:
            payment = Payment.objects.get(pk=order)
            before = int(payment.total_refunded_amount)
            report = httpx.Response(
                200, json=[{**event, "totalRefundedAmount": before}]
            )
            result = httpx.Response(
                200,
                json={
                    "status": "success",
                    "data": {
                        "refund": {
                            "referenceNumber": f"refund-{amount}",
                            "status": "COMPLETED",
                            "refundedAmount": amount,
                        },
                        "originalTransaction": {
                            **event,
                            "totalRefundedAmount": before + amount,
                        },
                    },
                },
            )
            with (
                patch.object(httpx.Client, "send", side_effect=[paid, report, result]),
                self.assertLogs("athm_tip.core.signals", level="INFO") as logs,
            ):
                refund = PaymentService.refund(
                    payment, Decimal(amount), idempotency_key=str(amount)
                )
            self.assertIn(str(refund.pk), logs.output[0])
            self.assertIn(f"remaining={balance}", logs.output[0])
            receipt = self.client.get(url)
            self.assertContains(receipt, title)
            self.assertContains(receipt, balance)
            self.assertNotContains(receipt, "Net amount")

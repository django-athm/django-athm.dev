from unittest.mock import patch
from uuid import uuid4

import httpx
from django.core import mail
from django.test import Client, TransactionTestCase, override_settings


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
        with patch.object(httpx.Client, "send", return_value=reply):
            response = self.client.post(
                "/athm/api/initiate/",
                {"total": "3.00", "phone_number": "7875551234"},
                content_type="application/json",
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
        for _ in range(2):
            response = Client().post(
                "/athm/webhook/", event, content_type="application/json"
            )
            self.assertEqual(response.status_code, 200)

        receipt = self.client.get(url)
        self.assertContains(receipt, "2.93")
        self.assertNotContains(receipt, event["email"])
        self.assertIn("no-store", receipt.headers["Cache-Control"])
        self.assertEqual(Client().get(url).status_code, 404)
        self.assertEqual(len(mail.outbox), 1)

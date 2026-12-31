import json

from django.conf import settings
from django.contrib import messages
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django_athm import views as athm
from django_athm.models import Payment, WebhookEvent


@never_cache
def tip_page(request):
    status = request.GET.get("status")
    if status == "cancelled":
        messages.warning(request, _("Payment was cancelled."))
    elif status == "expired":
        messages.error(request, _("Payment session expired. Please try again."))

    context = {
        "payments_enabled": bool(
            settings.DJANGO_ATHM_PUBLIC_TOKEN and settings.DJANGO_ATHM_PRIVATE_TOKEN
        ),
        "ATHM_CONFIG": {
            "total": 3.00,
            "subtotal": 3.00,
            "tax": 0.00,
            "metadata_1": str(_("Django ATHM Demo")),
            "metadata_2": str(_("Project Support Tip")),
            "theme": "btn",
            "lang": get_language(),
            "items": [
                {
                    "name": str(_("Tip")),
                    "description": str(_("Support Django ATHM Development")),
                    "quantity": "1",
                    "price": "3.00",
                    "tax": "0.00",
                    "metadata": "demo-tip",
                }
            ],
            "success_url": request.build_absolute_uri(reverse("core:thank_you")),
            "failure_url": request.build_absolute_uri(
                reverse("core:tip") + "?status=cancelled"
            ),
        },
    }
    return render(request, "tip.html", context)


def initiate_tip(request):
    response = athm.initiate(request)
    if response.status_code == 200:
        tip_id = json.loads(response.content)["ecommerce_id"]
        request.session["tip_ids"] = [*request.session.get("tip_ids", [])[-4:], tip_id]
    return response


@never_cache
def thank_you(request):
    payment = get_object_or_404(
        Payment,
        pk__in=request.session.get("tip_ids", []),
        reference_number=request.GET.get("reference_number", ""),
        status=Payment.Status.COMPLETED,
    )
    received = payment.webhook_events.filter(
        event_type=WebhookEvent.Type.ECOMMERCE_COMPLETED, processed=True
    ).exists()
    return render(
        request,
        "thank_you.html",
        {
            "payment": payment,
            "received": received,
            "local_checkout": request.get_host().partition(":")[0]
            in {"127.0.0.1", "localhost"},
            "remaining_charge": payment.total - payment.total_refunded_amount,
            "has_breakdown": payment.fee + payment.net_amount == payment.total,
        },
    )

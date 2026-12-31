import logging

from django.core.mail import mail_admins
from django.dispatch import receiver
from django_athm.signals import (
    payment_cancelled,
    payment_completed,
    payment_expired,
    refund_sent,
)

logger = logging.getLogger(__name__)


@receiver([payment_completed, payment_cancelled, payment_expired])
def log_payment(sender, payment, **kwargs):
    logger.info(
        "Payment %s %s total=$%s refunded=$%s",
        payment.pk,
        payment.status,
        f"{payment.total:.2f}",
        payment.total_refunded_amount,
    )


@receiver(payment_completed)
def notify_admins(sender, payment, **kwargs):
    mail_admins(
        f"ATH Móvil payment {payment.reference_number}",
        f"Checkout {payment.pk}\n"
        f"Paid ${payment.total:.2f}\n"
        f"Refunded ${payment.total_refunded_amount:.2f}\n"
        f"Processing fee ${payment.fee:.2f}\n"
        f"Payment date {payment.transaction_date or payment.created_at}",
    )


@receiver(refund_sent)
def handle_refund(sender, refund, payment, **kwargs):
    logger.info(
        "Refund %s completed for payment %s amount=$%s remaining=$%s",
        refund.pk,
        payment.pk,
        f"{refund.amount:.2f}",
        payment.refundable_amount,
    )

from celery import shared_task
from django.utils import timezone
from .models import *

@shared_task
def delete_expired_payments():
    expired = SolarPayment.objects.filter(expires_on__lte=timezone.now(),is_expired=True)
    count =expired.count()
    expired.delete()
    return f"Deleted {count} Expired Payments"
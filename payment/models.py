from django.db import models

from django.conf import settings
from django.utils import timezone
from dateutil.relativedelta import relativedelta

class Subscription(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        EXPIRED = 'EXPIRED', 'Expired'

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='subscription')
    stripe_price_id = models.CharField(max_length=255)
    stripe_subscription_id = models.CharField(max_length=255)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    start_date = models.DateTimeField(null=True)
    end_date = models.DateTimeField(null=True)

    def is_active(self):
        if not self.end_date:
            return False
        return self.end_date > timezone.now() and self.status == self.Status.ACTIVE

    def __str__(self):
        return f"{self.user.username} - ({self.status})"
    
# --- ADD THIS MODEL from stripe onetime payment ---
class Order(models.Model):
    """Represents a one-time purchase made by a subscribed user."""
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        COMPLETED = 'COMPLETED', 'Completed'
        FAILED = 'FAILED', 'Failed'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    product_name = models.CharField(max_length=200)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    stripe_checkout_id = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order {self.id} for {self.user.username} - {self.product_name} ({self.status})"
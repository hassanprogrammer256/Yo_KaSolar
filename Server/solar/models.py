import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from datetime import timedelta

SOLAR_PACKAGES = [
    ("classic", "Classic"),
    ("premium", "Premium"),
    ("vip", "V.I.P"),
    ("platinum", "Platinum"),
]

PAYMENT_PACKAGES = [
    ("daily", "Daily"),
    ("weekly", "Weekly"),
    ("monthly", "Monthly"),
]


class Customer(models.Model):
    name = models.CharField(max_length=50, default="Anonymous")
    phone_number = models.CharField(max_length=20, unique=True)
    nin = models.CharField(max_length=14,null=True,unique=True)

    def __str__(self):
        return self.name


class PaymentPackage(models.Model):
    name = models.CharField(
        max_length=10,
        choices=PAYMENT_PACKAGES,
        default="daily",
        unique=True,
    )
    amount = models.PositiveIntegerField(
        _("Amount accepted as Instalment"),
        default=0,
    )
    @property
    def package_duration(self):
        if self.name == 'daily':
            duration = 1
        if self.name == 'weekly':
            duration = 7
        if self.name == 'monthly':
            duration = 31
        else:
            duration= 0
        return duration

    def save(self, *args, **kwargs):
        package_amounts = {
            "daily": 1000,
            "weekly": 7000,
            "monthly": 30000,
        }
        if self.name not in package_amounts:
            raise ValueError("This payment package is not available.")

        self.amount = package_amounts[self.name]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.get_name_display()


class SolarPackage(models.Model):
    name = models.CharField(
        _("Package Name"),
        max_length=10,
        choices=SOLAR_PACKAGES,
        default="classic",
        unique=True,
    )
    minimum_amount = models.PositiveIntegerField(default=100000)
    maximum_amount = models.PositiveIntegerField(default=390000)
    payment_packages = models.ManyToManyField(
        PaymentPackage,
        blank=True,
        related_name="solar_packages",
    )

    def save(self, *args, **kwargs):
        ranges = {
            "classic": (100000, 390000),
            "premium": (400000, 690000),
            "vip": (700000, 1000000),
            "platinum": (1000001, 2000000),
        }
        self.minimum_amount, self.maximum_amount = ranges.get(
            self.name,
            (0, 0),
        )
        super().save(*args, **kwargs)

        accepted = {
            "classic": ["daily"],
            "premium": ["daily", "weekly", "monthly"],
            "vip": ["daily", "weekly", "monthly"],
            "platinum": ["monthly"],
        }.get(self.name, [])

        self.payment_packages.set(
            PaymentPackage.objects.filter(name__in=accepted)
        )

    @property
    def price_range(self):
        return {
            "min": self.minimum_amount,
            "max": self.maximum_amount,
        }

    @property
    def get_allowed_payment_packages(self):
        return list(
            self.payment_packages.values("id", "name", "amount")
        )

    def __str__(self):
        return self.get_name_display()


class Solar(models.Model):
    id = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        primary_key=True,
    )
    price = models.PositiveIntegerField(default=100000)
    package = models.ForeignKey(
        SolarPackage,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="solars",
    )
    amount_paid = models.PositiveIntegerField(default=0)
    pending_balance = models.PositiveIntegerField(default=0)
    is_fully_paid = models.BooleanField(default=False)
    customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="solars",
    )

    is_connected = models.BooleanField(default=False)
    last_seen_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        suitable_package = SolarPackage.objects.filter(
            minimum_amount__lte=self.price,
            maximum_amount__gte=self.price,
        ).first()

        if suitable_package:
            self.package = suitable_package
            
        self.amount_paid = 0.2 * self.price
        self.pending_balance = max(self.price - self.amount_paid, 0)
        self.is_fully_paid = self.pending_balance == 0
        super().save(*args, **kwargs)

    @property
    def is_payment_completed(self):
        return self.amount_paid >= self.price
    
    @property
    def token_expires_at(self):
        solar_payt = SolarPayment.objects.get(solar__id=self.id)
        return solar_payt.expires_on
    

    @property
    def solar_code(self):
        return str(self.id).replace("-", "")[:10].upper()

    @property
    def is_disconnected(self):
        return not self.is_connected

    def __str__(self):
        customer_name = self.customer.name if self.customer else "Unassigned"
        return f"{self.solar_code} - {customer_name}"


class Token(models.Model):
    solar = models.ForeignKey(
        Solar,
        on_delete=models.CASCADE,
        related_name="tokens",
    )
    code = models.CharField(max_length=50, unique=True)
    # Arduino supplies this exact date and time.
    expires_at = models.DateTimeField()
    has_expired = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        
        self.has_expired = self.expires_at <= timezone.now()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.solar.solar_code} - {self.code}"

class SolarPayment(models.Model):
    solar = models.ForeignKey(Solar,on_delete=models.SET_NULL,null=True)
    token=models.CharField(max_length=20,unique=True,editable=False,primary_key=True)
    paid_on= models.DateTimeField(auto_now_add=True,editable=False)
    payment_package = models.CharField(choices= PAYMENT_PACKAGES,default='daily')
    expires_on= models.DateTimeField(auto_now_add=True,editable=False)
    is_expired= models.BooleanField(default=False,editable=False)
    
    
    @property
    def duration(self) -> int:
        valid_packages = self.solar.package.get_allowed_payment_packages
        if self.payment_package in valid_packages:
            payt_pkg = PaymentPackage.objects.get(name=self.payment_package)
            return payt_pkg.package_duration
        else:
            return 1
        
    def save(self , *args , **kwargs):
        if not self.pk:
            self.expires_on = timezone.now() + timedelta(days=self.duration)
        super().save(*args , **kwargs)
    
    @property
    def days_remaining(self):
        delta = self.expires_on - timezone.now()
        return max(0, delta.days)
    
    @property
    def hours_remaining(self):
        delta = self.expires_on - timezone.now()
        return max(0, delta.total_seconds() /3600)
    
    def is_valid(self):
        return timezone.now() <= self.expires_on and not self.is_expired            
        
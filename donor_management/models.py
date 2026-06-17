import re
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


BLOOD_GROUPS = [
    ("O+", "O+"),
    ("O-", "O-"),
    ("A+", "A+"),
    ("A-", "A-"),
    ("B+", "B+"),
    ("B-", "B-"),
    ("AB+", "AB+"),
    ("AB-", "AB-"),
]


class Donor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    full_name = models.CharField(max_length=120, default="Unknown Donor")
    age = models.PositiveIntegerField(default=18)
    blood_group = models.CharField(max_length=5, choices=BLOOD_GROUPS, default="O+")
    contact_number = models.CharField(max_length=15, default="0000000000")
    address = models.TextField(default="Not provided")
    last_donation_date = models.DateField(null=True, blank=True)
    health_conditions = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        if self.age < 18 or self.age > 60:
            raise ValidationError("Donor age must be between 18 and 60.")
        if self.last_donation_date and self.last_donation_date > timezone.now().date():
            raise ValidationError("Last donation date cannot be in the future.")
        # Validate contact number: digits only, 7–15 characters.
        if not re.fullmatch(r"\d{7,15}", self.contact_number):
            raise ValidationError(
                "Contact number must contain only digits and be 7–15 characters long."
            )

    def can_donate_now(self):
        if not self.last_donation_date:
            return True, ""
        next_eligible_date = self.last_donation_date + timedelta(days=90)
        if timezone.now().date() < next_eligible_date:
            return False, f"Donor can donate again after {next_eligible_date}."
        return True, ""

    def __str__(self):
        return self.full_name


class Patient(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    full_name = models.CharField(max_length=120, default="Unknown Patient")
    blood_group = models.CharField(max_length=5, choices=BLOOD_GROUPS, default="O+")
    hospital_name = models.CharField(max_length=120, default="General Hospital")

    def __str__(self):
        return self.full_name


class BloodDonation(models.Model):
    STATUS_CHOICES = [("Pending", "Pending"), ("Approved", "Approved"), ("Rejected", "Rejected")]
    TEST_CHOICES = [("Pending", "Pending"), ("Safe", "Safe"), ("Unsafe", "Unsafe")]

    donor = models.ForeignKey(Donor, on_delete=models.CASCADE, related_name="donations")
    units = models.PositiveIntegerField(default=1)
    requested_on = models.DateTimeField(auto_now_add=True)
    approved_by = models.CharField(max_length=120, blank=True, default="")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Pending")
    testing_status = models.CharField(max_length=20, choices=TEST_CHOICES, default="Pending")
    remarks = models.CharField(max_length=255, blank=True, default="")

    def __str__(self):
        return f"{self.donor.full_name} - {self.units} units"


class BloodStock(models.Model):
    blood_group = models.CharField(max_length=5, choices=BLOOD_GROUPS)
    units = models.PositiveIntegerField(default=0)
    collection_date = models.DateField(default=timezone.now)
    expiry_date = models.DateField()
    testing_status = models.CharField(max_length=20, choices=BloodDonation.TEST_CHOICES, default="Pending")
    source_donation = models.ForeignKey(BloodDonation, on_delete=models.SET_NULL, null=True, blank=True)
    is_expired = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["expiry_date", "blood_group"]

    def clean(self):
        if self.expiry_date < self.collection_date:
            raise ValidationError("Expiry date cannot be before collection date.")

    def mark_expired_if_needed(self):
        expired = self.expiry_date < timezone.now().date()
        if self.is_expired != expired:
            self.is_expired = expired
            self.save(update_fields=["is_expired"])

    def __str__(self):
        return f"{self.blood_group} ({self.units} units)"


class BloodRequest(models.Model):
    PRIORITY_CHOICES = [("Normal", "Normal"), ("Emergency", "Emergency")]
    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Approved", "Approved"),
        ("Rejected", "Rejected"),
        ("Delivered", "Delivered"),
    ]

    patient_name = models.CharField(max_length=120, default="Unknown")
    hospital_name = models.CharField(max_length=120, default="General Hospital")
    blood_group = models.CharField(max_length=5, choices=BLOOD_GROUPS, default="O+")
    units_required = models.PositiveIntegerField(default=1)
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default="Normal")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Pending")
    request_date = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    notes = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        # Use a CASE-based ordering so Emergency always sorts before Normal.
        # A plain string sort on "-priority" puts "Normal" before "Emergency"
        # (N > E alphabetically), which is the opposite of the intended
        # emergency-first behaviour.
        ordering = [
            models.Case(
                models.When(priority="Emergency", then=0),
                models.When(priority="Normal", then=1),
                default=2,
                output_field=models.IntegerField(),
            ),
            "request_date",
        ]

    def __str__(self):
        return f"{self.patient_name} ({self.priority})"


class BloodIssue(models.Model):
    blood_request = models.OneToOneField(BloodRequest, on_delete=models.CASCADE, related_name="issue")
    issued_units = models.PositiveIntegerField(default=0)
    issued_on = models.DateTimeField(auto_now_add=True)
    issued_to = models.CharField(max_length=120, default="Hospital")
    delivery_status = models.CharField(max_length=20, default="In Transit")

    def __str__(self):
        return f"Issue #{self.id} for {self.blood_request.patient_name}"
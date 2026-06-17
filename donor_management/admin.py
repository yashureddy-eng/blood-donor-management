from django.contrib import admin

from .models import BloodDonation, BloodIssue, BloodRequest, BloodStock, Donor, Patient


@admin.register(Donor)
class DonorAdmin(admin.ModelAdmin):
    list_display = ("full_name", "age", "blood_group", "contact_number", "last_donation_date", "is_active")
    search_fields = ("full_name", "contact_number")


@admin.register(BloodDonation)
class BloodDonationAdmin(admin.ModelAdmin):
    list_display = ("donor", "units", "status", "testing_status", "requested_on")
    list_filter = ("status", "testing_status")


@admin.register(BloodStock)
class BloodStockAdmin(admin.ModelAdmin):
    list_display = ("blood_group", "units", "collection_date", "expiry_date", "testing_status", "is_expired")
    list_filter = ("blood_group", "testing_status", "is_expired")


@admin.register(BloodRequest)
class BloodRequestAdmin(admin.ModelAdmin):
    list_display = ("patient_name", "hospital_name", "blood_group", "units_required", "priority", "status")
    list_filter = ("priority", "status", "blood_group")


@admin.register(BloodIssue)
class BloodIssueAdmin(admin.ModelAdmin):
    list_display = ("blood_request", "issued_units", "issued_to", "delivery_status", "issued_on")


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ("full_name", "blood_group", "hospital_name")
from datetime import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from blockchain_logic.blockchain import blood_blockchain

from .models import BLOOD_GROUPS, BloodDonation, BloodRequest, BloodStock, Donor, Patient
from .services import approve_donation, approve_request_with_priority, expire_old_stock, log_critical_event

# Valid status values accepted by blood_request_status_view.
_VALID_REQUEST_STATUSES = {"approved", "rejected"}


def home(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return redirect("login")


@login_required(login_url="/login/")
def dashboard(request):
    expired_count = expire_old_stock()
    if expired_count:
        messages.warning(request, f"{expired_count} expired stock batches were automatically marked.")
    counts = {
        "total_donors": Donor.objects.filter(is_active=True).count(),
        "total_units": BloodStock.objects.filter(is_expired=False, testing_status="Safe").aggregate(Sum("units"))["units__sum"] or 0,
        "total_requests": BloodRequest.objects.count(),
        "approved_requests": BloodRequest.objects.filter(status="Approved").count(),
        "pending_emergency_requests": BloodRequest.objects.filter(status="Pending", priority="Emergency").count(),
        "stock_list": BloodStock.objects.all(),
    }
    return render(request, "admin_dashboard.html", counts)


@login_required(login_url="/login/")
def donor_list_view(request):
    # Filter by blood group and/or active status when query params are provided.
    blood_group = request.GET.get("blood_group", "").strip()
    show_inactive = request.GET.get("show_inactive", "") == "1"

    donors = Donor.objects.order_by("-created_at")
    if not show_inactive:
        donors = donors.filter(is_active=True)
    if blood_group:
        donors = donors.filter(blood_group=blood_group)

    return render(
        request,
        "donor_list.html",
        {
            "donors": donors,
            "blood_groups": BLOOD_GROUPS,
            "selected_blood_group": blood_group,
            "show_inactive": show_inactive,
        },
    )


@login_required(login_url="/login/")
def donor_create_view(request):
    if request.method == "POST":
        try:
            age_raw = request.POST.get("age", "").strip()
            if not age_raw:
                raise ValueError("Age is required.")
            donor = Donor(
                full_name=request.POST.get("full_name", "").strip(),
                age=int(age_raw),
                blood_group=request.POST.get("blood_group", "").strip(),
                contact_number=request.POST.get("contact_number", "").strip(),
                address=request.POST.get("address", "").strip(),
                health_conditions=request.POST.get("health_conditions", "").strip(),
            )
            last_donation = request.POST.get("last_donation_date", "").strip()
            if last_donation:
                donor.last_donation_date = datetime.strptime(last_donation, "%Y-%m-%d").date()
            donor.full_clean()
            donor.save()
            messages.success(request, "Donor registered successfully.")
        except (ValueError, ValidationError) as exc:
            messages.error(request, f"Invalid donor input: {exc}")
    return redirect("donors")


@login_required(login_url="/login/")
def donor_update_view(request, donor_id):
    donor = get_object_or_404(Donor, pk=donor_id)
    if request.method == "POST":
        try:
            age_raw = request.POST.get("age", "").strip()
            if not age_raw:
                raise ValueError("Age is required.")
            donor.full_name = request.POST.get("full_name", donor.full_name).strip()
            donor.age = int(age_raw)
            donor.blood_group = request.POST.get("blood_group", donor.blood_group).strip()
            donor.contact_number = request.POST.get("contact_number", donor.contact_number).strip()
            donor.address = request.POST.get("address", donor.address).strip()
            donor.health_conditions = request.POST.get("health_conditions", donor.health_conditions).strip()
            last_donation = request.POST.get("last_donation_date", "").strip()
            # Only update the date when a value is explicitly provided; an
            # empty field means "leave the existing date unchanged".
            if last_donation:
                donor.last_donation_date = datetime.strptime(last_donation, "%Y-%m-%d").date()
            donor.full_clean()
            donor.save()
            messages.success(request, "Donor updated successfully.")
        except (ValueError, ValidationError) as exc:
            messages.error(request, f"Update failed: {exc}")
    return redirect("donors")


@login_required(login_url="/login/")
def donor_delete_view(request, donor_id):
    donor = get_object_or_404(Donor, pk=donor_id)
    if request.method == "POST":
        donor.is_active = False
        donor.save(update_fields=["is_active"])
        messages.success(request, "Donor deactivated successfully.")
    return redirect("donors")


@login_required(login_url="/login/")
def donation_list_view(request):
    donations = BloodDonation.objects.select_related("donor").all().order_by("-requested_on")
    donors = Donor.objects.filter(is_active=True).order_by("full_name")
    return render(request, "donations.html", {"donations": donations, "donors": donors})


@login_required(login_url="/login/")
def donation_create_view(request):
    if request.method == "POST":
        try:
            donor = get_object_or_404(Donor, pk=request.POST.get("donor_id"))
            units_raw = request.POST.get("units", "").strip()
            if not units_raw:
                raise ValueError("Units is required.")
            units = int(units_raw)
            if units < 1:
                raise ValueError("Units must be at least 1.")
            eligible, reason = donor.can_donate_now()
            if not eligible:
                raise ValidationError(reason)
            donation = BloodDonation.objects.create(donor=donor, units=units)
            log_critical_event("DONATION_REQUESTED", {"donor": donor.full_name, "units": units})
            messages.success(request, f"Donation request #{donation.id} created.")
        except (ValueError, ValidationError) as exc:
            messages.error(request, f"Donation request failed: {exc}")
    return redirect("donation_list")


@login_required(login_url="/login/")
def donation_process_view(request, donation_id):
    donation = get_object_or_404(BloodDonation, pk=donation_id)
    if request.method == "POST":
        testing_status = request.POST.get("testing_status", "Pending")
        approved_by = request.POST.get("approved_by", "Admin").strip() or "Admin"
        try:
            approve_donation(donation, approved_by=approved_by, testing_status=testing_status)
            messages.success(request, f"Donation #{donation.id} processed as {testing_status}.")
        except ValidationError as exc:
            messages.error(request, str(exc))
    return redirect("donation_list")


@login_required(login_url="/login/")
def blood_requests_view(request):
    requests = BloodRequest.objects.all().order_by("-request_date")
    return render(request, "blood_requests.html", {"requests": requests, "blood_groups": BLOOD_GROUPS})


@login_required(login_url="/login/")
def blood_request_create_view(request):
    if request.method == "POST":
        try:
            units_raw = request.POST.get("units_required", "").strip()
            if not units_raw:
                raise ValueError("Units required is missing.")
            units_required = int(units_raw)
            if units_required < 1:
                raise ValueError("Units required must be at least 1.")
            blood_request = BloodRequest.objects.create(
                patient_name=request.POST.get("patient_name", "").strip(),
                hospital_name=request.POST.get("hospital_name", "").strip(),
                blood_group=request.POST.get("blood_group", "").strip(),
                units_required=units_required,
                priority=request.POST.get("priority", "Normal"),
                notes=request.POST.get("notes", "").strip(),
            )
            log_critical_event(
                "REQUEST_CREATED",
                {
                    "patient": blood_request.patient_name,
                    "hospital": blood_request.hospital_name,
                    "priority": blood_request.priority,
                    "units": blood_request.units_required,
                },
            )
            messages.success(request, "Blood request created successfully.")
        except (ValueError, ValidationError) as exc:
            messages.error(request, f"Invalid request input: {exc}")
    return redirect("requests")


@login_required(login_url="/login/")
def blood_request_status_view(request, request_id, status):
    # Validate the status value from the URL *before* touching the database.
    # The URL pattern accepts any string, so we must whitelist explicitly.
    if status.lower() not in _VALID_REQUEST_STATUSES:
        messages.error(request, "Invalid status.")
        return redirect("requests")

    blood_request = get_object_or_404(BloodRequest, pk=request_id)
    if request.method == "POST":
        normalised_status = status.capitalize()
        if normalised_status == "Approved":
            try:
                approve_request_with_priority(blood_request)
                messages.success(request, "Request approved and blood issued.")
            except ValidationError as exc:
                messages.error(request, str(exc))
        else:
            blood_request.status = "Rejected"
            blood_request.save(update_fields=["status"])
            log_critical_event("REQUEST_REJECTED", {"request_id": blood_request.id, "patient": blood_request.patient_name})
            messages.warning(request, "Request rejected.")
    return redirect("requests")


@login_required(login_url="/login/")
def blood_request_delete_view(request, request_id):
    blood_request = get_object_or_404(BloodRequest, pk=request_id)
    if request.method == "POST":
        blood_request.delete()
        messages.success(request, "Request deleted.")
    return redirect("requests")


@login_required(login_url="/login/")
def stock_list_view(request):
    expire_old_stock()
    stocks = BloodStock.objects.all()
    return render(request, "stock_list.html", {"stocks": stocks, "blood_groups": BLOOD_GROUPS})


@login_required(login_url="/login/")
def stock_create_view(request):
    if request.method == "POST":
        try:
            collection_date_raw = request.POST.get("collection_date", "").strip()
            expiry_date_raw = request.POST.get("expiry_date", "").strip()
            units_raw = request.POST.get("units", "").strip()
            if not collection_date_raw:
                raise ValueError("Collection date is required.")
            if not expiry_date_raw:
                raise ValueError("Expiry date is required.")
            if not units_raw:
                raise ValueError("Units is required.")
            units = int(units_raw)
            if units < 1:
                raise ValueError("Units must be at least 1.")
            collection_date = datetime.strptime(collection_date_raw, "%Y-%m-%d").date()
            expiry_date = datetime.strptime(expiry_date_raw, "%Y-%m-%d").date()
            stock = BloodStock(
                blood_group=request.POST.get("blood_group", "").strip(),
                units=units,
                collection_date=collection_date,
                expiry_date=expiry_date,
                testing_status=request.POST.get("testing_status", "Pending"),
            )
            stock.full_clean()
            stock.save()
            messages.success(request, "Stock batch added.")
        except (ValueError, ValidationError) as exc:
            messages.error(request, f"Stock add failed: {exc}")
    return redirect("stock")


@login_required(login_url="/login/")
def stock_update_view(request, stock_id):
    stock = get_object_or_404(BloodStock, pk=stock_id)
    if request.method == "POST":
        try:
            stock.units = int(request.POST.get("units", stock.units))
            stock.testing_status = request.POST.get("testing_status", stock.testing_status)
            stock.is_expired = request.POST.get("is_expired") == "on"
            stock.save()
            messages.success(request, "Stock batch updated.")
        except ValueError as exc:
            messages.error(request, f"Stock update failed: {exc}")
    return redirect("stock")


@login_required(login_url="/login/")
def stock_delete_view(request, stock_id):
    stock = get_object_or_404(BloodStock, pk=stock_id)
    if request.method == "POST":
        stock.delete()
        messages.success(request, "Stock batch deleted.")
    return redirect("stock")


@login_required(login_url="/login/")
def patient_list_view(request):
    patients = Patient.objects.all().order_by("full_name")
    return render(request, "patients.html", {"patients": patients, "blood_groups": BLOOD_GROUPS})


@login_required(login_url="/login/")
def patient_create_view(request):
    if request.method == "POST":
        try:
            patient = Patient(
                full_name=request.POST.get("full_name", "").strip(),
                blood_group=request.POST.get("blood_group", "").strip(),
                hospital_name=request.POST.get("hospital_name", "").strip(),
            )
            patient.full_clean()
            patient.save()
            messages.success(request, "Patient added successfully.")
        except (ValueError, ValidationError) as exc:
            messages.error(request, f"Invalid patient data: {exc}")
    return redirect("patients")


@login_required(login_url="/login/")
def patient_update_view(request, patient_id):
    patient = get_object_or_404(Patient, pk=patient_id)
    if request.method == "POST":
        try:
            patient.full_name = request.POST.get("full_name", patient.full_name).strip()
            patient.blood_group = request.POST.get("blood_group", patient.blood_group).strip()
            patient.hospital_name = request.POST.get("hospital_name", patient.hospital_name).strip()
            patient.full_clean()
            patient.save()
            messages.success(request, "Patient updated successfully.")
        except (ValueError, ValidationError) as exc:
            messages.error(request, f"Update failed: {exc}")
    return redirect("patients")


@login_required(login_url="/login/")
def patient_delete_view(request, patient_id):
    patient = get_object_or_404(Patient, pk=patient_id)
    if request.method == "POST":
        patient.delete()
        messages.success(request, "Patient removed.")
    return redirect("patients")


@login_required(login_url="/login/")
def history_view(request):
    chain_data = blood_blockchain.chain
    return render(request, "history.html", {"chain": chain_data})
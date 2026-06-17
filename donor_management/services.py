from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from blockchain_logic.blockchain import blood_blockchain

from .models import BloodDonation, BloodIssue, BloodRequest, BloodStock


def log_critical_event(event_type, payload):
    data = {"event_type": event_type, "payload": payload}
    last_block = blood_blockchain.get_last_block()
    previous_hash = blood_blockchain.hash(last_block)
    blood_blockchain.create_block(previous_hash=previous_hash, data=data)


def expire_old_stock():
    expired_count = 0
    for stock in BloodStock.objects.filter(is_expired=False):
        if stock.expiry_date < timezone.now().date():
            stock.is_expired = True
            stock.save(update_fields=["is_expired"])
            expired_count += 1
    return expired_count


def get_available_units(blood_group):
    expire_old_stock()
    safe_batches = BloodStock.objects.filter(
        blood_group=blood_group,
        testing_status="Safe",
        is_expired=False,
        units__gt=0,
    )
    return sum(batch.units for batch in safe_batches)


def ensure_donor_eligible(donor):
    is_eligible, reason = donor.can_donate_now()
    if not is_eligible:
        raise ValidationError(reason)


@transaction.atomic
def approve_donation(donation, approved_by, testing_status):
    if donation.status != "Pending":
        raise ValidationError("Only pending donations can be processed.")
    ensure_donor_eligible(donation.donor)
    # Guard against a race condition where two pending donations for the same
    # donor are approved in quick succession.  After the first approval the
    # donor's last_donation_date is updated, so a second approval within the
    # same transaction window would bypass the 90-day check.  We explicitly
    # reject any second approval attempt here.
    already_approved_today = (
        BloodDonation.objects.filter(
            donor=donation.donor,
            status="Approved",
        )
        .exclude(pk=donation.pk)
        .exists()
    )
    if already_approved_today:
        raise ValidationError(
            "This donor already has an approved donation on record. "
            "They must wait 90 days before donating again."
        )

    donation.status = "Approved" if testing_status == "Safe" else "Rejected"
    donation.testing_status = testing_status
    donation.approved_by = approved_by
    donation.save()

    if testing_status == "Safe":
        collection_date = timezone.now().date()
        expiry_date = collection_date + timedelta(days=35)
        BloodStock.objects.create(
            blood_group=donation.donor.blood_group,
            units=donation.units,
            collection_date=collection_date,
            expiry_date=expiry_date,
            testing_status="Safe",
            source_donation=donation,
        )
        donation.donor.last_donation_date = collection_date
        donation.donor.save(update_fields=["last_donation_date"])
        log_critical_event(
            "DONATION_APPROVED",
            {"donor": donation.donor.full_name, "blood_group": donation.donor.blood_group, "units": donation.units},
        )
    else:
        log_critical_event(
            "DONATION_REJECTED",
            {"donor": donation.donor.full_name, "reason": "Unsafe blood test"},
        )


def _higher_priority_pending_exists(target_request):
    if target_request.priority == "Emergency":
        return False
    return BloodRequest.objects.filter(
        status="Pending",
        priority="Emergency",
        blood_group=target_request.blood_group,
    ).exclude(pk=target_request.pk).exists()


@transaction.atomic
def approve_request_with_priority(blood_request):
    if blood_request.status != "Pending":
        raise ValidationError("Only pending requests can be approved.")
    if _higher_priority_pending_exists(blood_request):
        raise ValidationError("Emergency request exists for same blood group. Approve that first.")

    required = blood_request.units_required
    available = get_available_units(blood_request.blood_group)
    if available < required:
        raise ValidationError(f"Insufficient safe stock. Required {required}, available {available}.")

    batches = BloodStock.objects.filter(
        blood_group=blood_request.blood_group,
        testing_status="Safe",
        is_expired=False,
        units__gt=0,
    ).order_by("expiry_date", "collection_date")

    remaining = required
    for batch in batches:
        if remaining <= 0:
            break
        deduct = min(batch.units, remaining)
        batch.units -= deduct
        batch.save(update_fields=["units"])
        remaining -= deduct

    blood_request.status = "Approved"
    blood_request.approved_at = timezone.now()
    blood_request.save(update_fields=["status", "approved_at"])

    BloodIssue.objects.update_or_create(
        blood_request=blood_request,
        defaults={
            "issued_units": required,
            "issued_to": blood_request.hospital_name,
            "delivery_status": "Delivered",
        },
    )

    log_critical_event(
        "REQUEST_APPROVED",
        {
            "patient": blood_request.patient_name,
            "hospital": blood_request.hospital_name,
            "blood_group": blood_request.blood_group,
            "units": required,
            "priority": blood_request.priority,
        },
    )

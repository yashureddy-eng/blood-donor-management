from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import BloodDonation, BloodRequest, BloodStock, Donor


class RealWorldWorkflowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="stafftest",
            password="HospitalTest9!x",
        )
        self.client.login(username="stafftest", password="HospitalTest9!x")

    # ── Donor registration ────────────────────────────────────────────────────

    def test_donor_age_validation(self):
        """Donors under 18 must be rejected."""
        create_response = self.client.post(
            reverse("donor_create"),
            {
                "full_name": "John Doe",
                "age": 15,
                "blood_group": "A+",
                "contact_number": "9999999999",
                "address": "Hyderabad",
            },
        )
        self.assertEqual(create_response.status_code, 302)
        self.assertFalse(Donor.objects.filter(full_name="John Doe").exists())

    def test_donor_contact_number_validation(self):
        """Non-numeric or too-short contact numbers must be rejected."""
        for bad_number in ("abc", "123", "phone-number"):
            self.client.post(
                reverse("donor_create"),
                {
                    "full_name": "Bad Contact",
                    "age": 25,
                    "blood_group": "B+",
                    "contact_number": bad_number,
                    "address": "Test City",
                },
            )
        self.assertFalse(Donor.objects.filter(full_name="Bad Contact").exists())

    def test_donor_create_missing_age(self):
        """Submitting without an age must not create a donor."""
        self.client.post(
            reverse("donor_create"),
            {
                "full_name": "No Age Donor",
                "age": "",
                "blood_group": "O+",
                "contact_number": "9876543210",
                "address": "Somewhere",
            },
        )
        self.assertFalse(Donor.objects.filter(full_name="No Age Donor").exists())

    # ── Search / filter ───────────────────────────────────────────────────────

    def test_donor_list_defaults_to_active_only(self):
        """The donor list must hide inactive donors by default."""
        Donor.objects.create(
            full_name="Active Donor",
            age=30,
            blood_group="A+",
            contact_number="9000000001",
            address="City A",
            is_active=True,
        )
        Donor.objects.create(
            full_name="Inactive Donor",
            age=30,
            blood_group="A+",
            contact_number="9000000002",
            address="City B",
            is_active=False,
        )
        response = self.client.get(reverse("donors"))
        self.assertEqual(response.status_code, 200)
        donors_in_context = list(response.context["donors"])
        names = [d.full_name for d in donors_in_context]
        self.assertIn("Active Donor", names)
        self.assertNotIn("Inactive Donor", names)

    def test_donor_list_filter_by_blood_group(self):
        """Filtering by blood group must return only matching donors."""
        Donor.objects.create(
            full_name="Donor A+",
            age=25,
            blood_group="A+",
            contact_number="9000000003",
            address="City",
        )
        Donor.objects.create(
            full_name="Donor O+",
            age=25,
            blood_group="O+",
            contact_number="9000000004",
            address="City",
        )
        response = self.client.get(reverse("donors") + "?blood_group=A%2B")
        self.assertEqual(response.status_code, 200)
        names = [d.full_name for d in response.context["donors"]]
        self.assertIn("Donor A+", names)
        self.assertNotIn("Donor O+", names)

    def test_donor_list_show_inactive_flag(self):
        """show_inactive=1 must include deactivated donors."""
        Donor.objects.create(
            full_name="Deactivated",
            age=40,
            blood_group="B-",
            contact_number="9000000005",
            address="City",
            is_active=False,
        )
        response = self.client.get(reverse("donors") + "?show_inactive=1")
        names = [d.full_name for d in response.context["donors"]]
        self.assertIn("Deactivated", names)

    # ── Blood request status ──────────────────────────────────────────────────

    def test_invalid_status_in_url_is_rejected(self):
        """An arbitrary string in the status URL segment must be rejected."""
        donor = Donor.objects.create(
            full_name="Test Donor",
            age=28,
            blood_group="O+",
            contact_number="9000000006",
            address="City",
        )
        BloodDonation.objects.create(donor=donor, units=1)
        blood_request = BloodRequest.objects.create(
            patient_name="Test Patient",
            hospital_name="Test Hospital",
            blood_group="O+",
            units_required=1,
        )
        response = self.client.post(
            reverse("blood_request_status", args=[blood_request.id, "hacked"])
        )
        # Must redirect back to requests without changing status.
        self.assertEqual(response.status_code, 302)
        blood_request.refresh_from_db()
        self.assertEqual(blood_request.status, "Pending")

    # ── Login redirect ────────────────────────────────────────────────────────

    def test_login_redirects_to_dashboard(self):
        """Successful login must redirect to /dashboard/, not /admin/."""
        self.client.logout()
        response = self.client.post(
            reverse("login"),
            {"username": "stafftest", "password": "HospitalTest9!x"},
            follow=True,
        )
        self.assertRedirects(response, "/dashboard/")

    # ── End-to-end donation → request → issue ────────────────────────────────

    def test_end_to_end_donation_request_issue(self):
        donor = Donor.objects.create(
            full_name="Eligible Donor",
            age=28,
            blood_group="O+",
            contact_number="9999999999",
            address="Warangal",
        )
        donate_response = self.client.post(
            reverse("donation_create"),
            {"donor_id": donor.id, "units": 2},
        )
        self.assertEqual(donate_response.status_code, 302)
        donation = BloodDonation.objects.get(donor=donor)

        process_response = self.client.post(
            reverse("donation_process", args=[donation.id]),
            {"approved_by": "Dr. Admin", "testing_status": "Safe"},
        )
        self.assertEqual(process_response.status_code, 302)
        donation.refresh_from_db()
        self.assertEqual(donation.status, "Approved")
        self.assertEqual(BloodStock.objects.filter(blood_group="O+", testing_status="Safe").count(), 1)

        create_request = self.client.post(
            reverse("blood_request_create"),
            {
                "patient_name": "Patient A",
                "hospital_name": "City Hospital",
                "blood_group": "O+",
                "units_required": 1,
                "priority": "Emergency",
            },
        )
        self.assertEqual(create_request.status_code, 302)
        blood_request = BloodRequest.objects.get(patient_name="Patient A")
        self.assertEqual(blood_request.status, "Pending")

        approve_request = self.client.post(reverse("blood_request_status", args=[blood_request.id, "approved"]))
        self.assertEqual(approve_request.status_code, 302)
        blood_request.refresh_from_db()
        self.assertEqual(blood_request.status, "Approved")

    def test_double_donation_approval_blocked(self):
        """A donor with an already-approved donation must not be approved again."""
        donor = Donor.objects.create(
            full_name="Double Donor",
            age=30,
            blood_group="B+",
            contact_number="8888888888",
            address="Test City",
        )
        # Create and approve the first donation.
        d1 = BloodDonation.objects.create(donor=donor, units=1)
        self.client.post(
            reverse("donation_process", args=[d1.id]),
            {"approved_by": "Dr. A", "testing_status": "Safe"},
        )
        d1.refresh_from_db()
        self.assertEqual(d1.status, "Approved")

        # Create a second donation and attempt to approve it immediately.
        d2 = BloodDonation.objects.create(donor=donor, units=1)
        self.client.post(
            reverse("donation_process", args=[d2.id]),
            {"approved_by": "Dr. B", "testing_status": "Safe"},
        )
        d2.refresh_from_db()
        # The second approval must be blocked.
        self.assertNotEqual(d2.status, "Approved")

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

    def test_donor_age_validation(self):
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

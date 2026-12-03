
import os
from unittest.mock import MagicMock, patch

from django.test import TestCase
from django.urls import reverse

from .models import SmsAttempt

from .sms_service import SmsServiceError

class SmsApplicationTests(TestCase):
    @patch.dict(os.environ, {"SMS_PROVIDER": "mock"}, clear=False)
    def test_mock_submission_does_not_require_twilio_credentials(self):
        response = self.client.post(
            reverse("send_sms"),
            {"recipient": "+639171234567", "message": "Test message"},
        )

        self.assertRedirects(response, reverse("send_sms"))
        attempt = SmsAttempt.objects.get()
        self.assertEqual(attempt.status, SmsAttempt.Status.SUBMITTED)
        self.assertEqual(attempt.provider_sid, "DEMO-SMS")

    def test_empty_phone_number_is_rejected(self):
        response = self.client.post(
            reverse("send_sms"),
            {"recipient": "", "message": "Test message"},
        )
        self.assertContains(response, "This field is required.")
        self.assertEqual(SmsAttempt.objects.count(), 0)

    def test_empty_message_is_rejected(self):
        response = self.client.post(
            reverse("send_sms"),
            {"recipient": "+639171234567", "message": ""},
        )
        self.assertContains(response, "This field is required.")
        self.assertEqual(SmsAttempt.objects.count(), 0)

    def test_invalid_phone_number_is_rejected(self):
        response = self.client.post(
            reverse("send_sms"),
            {"recipient": "09171234567", "message": "Test message"},
        )
        self.assertContains(
            response,
            "Enter a valid international phone number starting with +.",
        )
        self.assertEqual(SmsAttempt.objects.count(), 0)

    @patch.dict(
        os.environ,
        {
            "SMS_PROVIDER": "twilio",
            "TWILIO_ACCOUNT_SID": "test-sid",
            "TWILIO_AUTH_TOKEN": "test-token",
            "TWILIO_PHONE_NUMBER": "+15005550006",
        },
    )
    @patch("sms_app.views.Client")
    def test_valid_submission_records_provider_sid(self, mock_client):
        provider_message = MagicMock()
        provider_message.sid = "SM123"
        provider_message.status = "queued"
        mock_client.return_value.messages.create.return_value = provider_message

        response = self.client.post(
            reverse("send_sms"),
            {"recipient": "+639171234567", "message": "Test message"},
        )

        self.assertRedirects(response, reverse("send_sms"))
        attempt = SmsAttempt.objects.get()
        self.assertEqual(attempt.status, SmsAttempt.Status.SUBMITTED)
        self.assertEqual(attempt.provider_sid, "SM123")

    def test_completely_empty_post_is_rejected(self):
        response = self.client.post(reverse("send_sms"), {})

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].is_bound)
        self.assertIn("recipient", response.context["form"].errors)
        self.assertIn("message", response.context["form"].errors)
        self.assertEqual(SmsAttempt.objects.count(), 0)

    @patch.dict(os.environ, {"SMS_PROVIDER": "unisms"})
    @patch("sms_app.views.send_unisms")
    def test_unisms_submission(self, mock_send):
        mock_send.return_value = ("msg_test123", "pending")

        response = self.client.post(
            reverse("send_sms"),
            {
                "recipient": "+639171234567",
                "message": "IT120 test message.",
            },
        )

        self.assertRedirects(response, reverse("send_sms"))

        mock_send.assert_called_once_with(
            "+639171234567",
            "IT120 test message.",
        )

        attempt = SmsAttempt.objects.get()

        self.assertEqual(
            attempt.status, SmsAttempt.Status.SUBMITTED
        )
        self.assertEqual(attempt.provider_sid, "msg_test123")
        self.assertEqual(attempt.provider_status, "pending")

    @patch.dict(os.environ, {"SMS_PROVIDER": "unisms"})
    @patch("sms_app.views.send_unisms")
    def test_unisms_invalid_inputs(self, mock_send):
        cases = [
            ("+12025550123", "IT120 test message.", "recipient"),
            ("+639171234567", "Short", "message"),
            ("+639171234567", "A" * 671, "message"),
        ]

        for recipient, message, field in cases:
            with self.subTest(field=field, message_length=len(message)):
                response = self.client.post(
                    reverse("send_sms"),
                    {
                        "recipient": recipient,
                        "message": message,
                    },
                )

                self.assertEqual(response.status_code, 200)
                self.assertIn(
                    field, response.context["form"].errors
                )

        mock_send.assert_not_called()
        self.assertEqual(SmsAttempt.objects.count(), 0)

    def test_provider_character_limits(self):
        cases = [
            ("mock", 1600, "Demo Mode"),
            ("unisms", 670, "Live Mode"),
        ]

        for provider, limit, label in cases:
            with self.subTest(provider=provider):
                with patch.dict(os.environ, {"SMS_PROVIDER": provider}):
                    response = self.client.get(reverse("send_sms"))

                    self.assertEqual(response.status_code, 200)
                    self.assertContains(response, label)
                    self.assertContains(
                        response,
                        f'id="character-count">0</span>/{limit}'
                    )

    @patch.dict(os.environ, {"SMS_PROVIDER": "unisms"})
    @patch("sms_app.views.send_unisms")
    def test_unisms_failure_feedback(self, mock_send):
        error_message = "UniSMS rejected the SMS request."
        mock_send.side_effect = SmsServiceError(error_message)

        response = self.client.post(
            reverse("send_sms"),
            {
                "recipient": "+639171234567",
                "message": "IT120 test message.",
            },
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, error_message)

        attempt = SmsAttempt.objects.get()

        self.assertEqual(
            attempt.status, SmsAttempt.Status.FAILED
        )
        self.assertEqual(attempt.result_detail, error_message)
        mock_send.assert_called_once()

    @patch.dict(os.environ, {"SMS_PROVIDER": "mock"})
    def test_sms_history_privacy_and_status(self):
        SmsAttempt.objects.create(
            recipient="+12025550123",
            message="Simulated test message.",
            status=SmsAttempt.Status.SUBMITTED,
            provider_sid="DEMO-SMS",
            provider_status="submitted",
        )

        SmsAttempt.objects.create(
            recipient="+639181234567",
            message="Live test record.",
            status=SmsAttempt.Status.SUBMITTED,
            provider_sid="msg_test123",
            provider_status="pending",
        )

        response = self.client.get(reverse("send_sms"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Simulated")
        self.assertContains(response, "Submitted")
        self.assertContains(response, "pending")

        self.assertContains(response, "•••••••0123")
        self.assertContains(response, "•••••••4567")

        self.assertNotContains(response, "+12025550123")
        self.assertNotContains(response, "+639181234567")

    @patch.dict(os.environ, {"SMS_PROVIDER": "mock"})
    def test_csrf_protection(self):
        from django.test import Client

        client = Client(enforce_csrf_checks=True)
        url = reverse("send_sms")

        data = {
            "recipient": "+639171234567",
            "message": "IT120 security test message.",
        }

        response = client.post(url, data)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(SmsAttempt.objects.count(), 0)

        client.get(url)
        token = client.cookies["csrftoken"].value

        response = client.post(
            url,
            data,
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertRedirects(response, url)
        self.assertEqual(SmsAttempt.objects.count(), 1)
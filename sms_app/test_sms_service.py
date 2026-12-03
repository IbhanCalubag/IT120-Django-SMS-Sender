from requests.exceptions import Timeout
from unittest.mock import patch
from django.test import SimpleTestCase

from .sms_service import send_unisms, SmsServiceError


class UniSmsServiceTests(SimpleTestCase):

    @patch.dict("os.environ", {
        "UNISMS_API_KEY": "test-key",
        "UNISMS_SENDER_ID": "Unisoft",
    })
    @patch("sms_app.sms_service.requests.post")
    def test_successful_submission(self, mock_post):
        mock_post.return_value.status_code = 201
        mock_post.return_value.json.return_value = {
            "message": {
                "reference_id": "msg_test123",
                "status": "pending",
            }
        }

        result = send_unisms(
            "+639171234567",
            "IT120 test message."
        )

        self.assertEqual(result, ("msg_test123", "pending"))

        mock_post.assert_called_once_with(
            "https://unismsapi.com/api/sms",
            auth=("test-key", ""),
            json={
                "recipient": "+639171234567",
                "content": "IT120 test message.",
                "sender_id": "Unisoft",
            },
            timeout=15,
            allow_redirects=False,
        )

    @patch.dict("os.environ", {
        "UNISMS_API_KEY": "",
        "UNISMS_SENDER_ID": "Unisoft",
    })
    @patch("sms_app.sms_service.requests.post")
    def test_missing_credentials(self, mock_post):
        with self.assertRaisesMessage(
            SmsServiceError,
            "UniSMS credentials are not configured."
        ):
            send_unisms(
                "+639171234567",
                "IT120 test message."
            )

        mock_post.assert_not_called()

    @patch.dict("os.environ", {
        "UNISMS_API_KEY": "invalid-test-key",
        "UNISMS_SENDER_ID": "Unisoft",
    })
    @patch("sms_app.sms_service.requests.post")
    def test_invalid_credentials(self, mock_post):
        mock_post.return_value.status_code = 401

        with self.assertRaisesMessage(
            SmsServiceError,
            "Invalid UniSMS API credentials."
        ):
            send_unisms(
                "+639171234567",
                "IT120 test message."
            )

        mock_post.assert_called_once()

    @patch.dict("os.environ", {
        "UNISMS_API_KEY": "test-key",
        "UNISMS_SENDER_ID": "Unisoft",
    })
    @patch("sms_app.sms_service.requests.post")
    def test_network_timeout(self, mock_post):
        mock_post.side_effect = Timeout("Connection timed out")

        with self.assertRaisesMessage(
            SmsServiceError,
            "Could not confirm the SMS submission."
        ):
            send_unisms(
                "+639171234567",
                "IT120 test message."
            )

        mock_post.assert_called_once()

    @patch.dict("os.environ", {
        "UNISMS_API_KEY": "test-key",
        "UNISMS_SENDER_ID": "Unisoft",
    })
    @patch("sms_app.sms_service.requests.post")
    def test_provider_rejection(self, mock_post):
        mock_post.return_value.status_code = 400

        with self.assertRaisesMessage(
            SmsServiceError,
            "UniSMS rejected the SMS request."
        ):
            send_unisms(
                "+639171234567",
                "IT120 test message."
            )

    @patch.dict("os.environ", {
        "UNISMS_API_KEY": "test-key",
        "UNISMS_SENDER_ID": "Unisoft",
    })
    @patch("sms_app.sms_service.requests.post")
    def test_rate_limit(self, mock_post):
        mock_post.return_value.status_code = 429

        with self.assertRaisesMessage(
            SmsServiceError,
            "SMS request limit reached."
        ):
            send_unisms(
                "+639171234567",
                "IT120 test message."
            )
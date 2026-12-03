import os
import requests


class SmsServiceError(Exception):
    pass


def send_unisms(recipient, message):
    api_key = os.getenv("UNISMS_API_KEY", "").strip()
    sender_id = os.getenv("UNISMS_SENDER_ID", "").strip()

    if not api_key or not sender_id:
        raise SmsServiceError(
            "UniSMS credentials are not configured."
        )

    try:
        response = requests.post(
            "https://unismsapi.com/api/sms",
            auth=(api_key, ""),
            json={
                "recipient": recipient,
                "content": message,
                "sender_id": sender_id,
            },
            timeout=15,
            allow_redirects=False,
        )
    except requests.RequestException:
        raise SmsServiceError(
            "Could not confirm the SMS submission. "
            "Check the provider before retrying."
        ) from None

    if response.status_code == 401:
        raise SmsServiceError("Invalid UniSMS API credentials.")

    if response.status_code == 429:
        raise SmsServiceError("SMS request limit reached.")

    if response.status_code != 201:
        raise SmsServiceError("UniSMS rejected the SMS request.")

    try:
        result = response.json()["message"]
        reference_id = result["reference_id"]
        status = result["status"]

        if not reference_id:
            raise ValueError
    except (ValueError, KeyError, TypeError):
        raise SmsServiceError(
            "Could not verify the UniSMS response."
        ) from None

    if status not in ("pending", "retrying", "sent"):
        raise SmsServiceError("SMS submission was not confirmed.")

    return reference_id, status
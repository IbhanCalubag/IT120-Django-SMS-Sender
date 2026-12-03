import os
from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods
from twilio.base.exceptions import TwilioRestException
from twilio.rest import Client

from .forms import SmsForm
from .models import SmsAttempt
from .sms_service import send_unisms, SmsServiceError


@require_http_methods(["GET", "POST"])
def send_sms(request):
    form = SmsForm(request.POST if request.method == "POST" else None)

    if request.method == "POST" and form.is_valid():
        recipient = form.cleaned_data["recipient"]
        message_text = form.cleaned_data["message"]

        provider = os.getenv("SMS_PROVIDER", "mock").lower()
        account_sid = os.getenv("TWILIO_ACCOUNT_SID")
        auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        from_number = os.getenv("TWILIO_PHONE_NUMBER")

        if provider == "mock":
            SmsAttempt.objects.create(
                recipient=recipient,
                message=message_text,
                status=SmsAttempt.Status.SUBMITTED,
                provider_sid="DEMO-SMS",
                provider_status="submitted",
                result_detail="Demo SMS request submitted locally.",
            )
            messages.success(
                request,
                "Demo SMS submitted successfully. No real text message was sent.",
            )
            return redirect("send_sms")
        if provider == "unisms":
            try:
                reference_id, provider_status = send_unisms(
                    recipient, message_text
                )

                SmsAttempt.objects.create(
                    recipient=recipient,
                    message=message_text,
                    status=SmsAttempt.Status.SUBMITTED,
                    provider_sid=reference_id,
                    provider_status=provider_status,
                    result_detail="SMS request accepted by UniSMS.",
                )

                messages.success(
                    request,
                    "SMS request submitted successfully. "
                    "Final delivery is subject to provider confirmation.",
                )

            except SmsServiceError as error:
                SmsAttempt.objects.create(
                    recipient=recipient,
                    message=message_text,
                    status=SmsAttempt.Status.FAILED,
                    result_detail=str(error),
                )

                messages.error(request, str(error))

            return redirect("send_sms")
        
        missing_credentials = [
            name
            for name, value in (
                ("TWILIO_ACCOUNT_SID", account_sid),
                ("TWILIO_AUTH_TOKEN", auth_token),
                ("TWILIO_PHONE_NUMBER", from_number),
            )
            if not value
        ]

        if missing_credentials:
            SmsAttempt.objects.create(
                recipient=recipient,
                message=message_text,
                status=SmsAttempt.Status.FAILED,
                result_detail="SMS provider credentials are not configured.",
            )
            messages.error(
                request,
                "SMS provider is not configured. Check the server environment settings.",
            )
            return redirect("send_sms")

        try:
            client = Client(account_sid, auth_token)
            provider_message = client.messages.create(
                to=recipient,
                from_=from_number,
                body=message_text,
            )

            SmsAttempt.objects.create(
                recipient=recipient,
                message=message_text,
                status=SmsAttempt.Status.SUBMITTED,
                provider_sid=provider_message.sid,
                provider_status=provider_message.status,
                result_detail="SMS request accepted by the provider.",
            )
            messages.success(
                request,
                "SMS request submitted successfully. Final delivery is subject to provider confirmation.",
            )
        except TwilioRestException:
            SmsAttempt.objects.create(
                recipient=recipient,
                message=message_text,
                status=SmsAttempt.Status.FAILED,
                result_detail="Provider rejected the SMS request.",
            )
            messages.error(
                request,
                "The SMS provider rejected the request. Check the recipient and provider account.",
            )
        except Exception:
            SmsAttempt.objects.create(
                recipient=recipient,
                message=message_text,
                status=SmsAttempt.Status.FAILED,
                result_detail="Network or provider connection failed.",
            )
            messages.error(
                request,
                "Could not connect to the SMS provider. Please try again later.",
            )

        return redirect("send_sms")

    return render(
        request,
        "sms_app/send_sms.html",
        {
            "form": form,
            "attempts": SmsAttempt.objects.all()[:10],
            "provider": os.getenv("SMS_PROVIDER", "mock").lower(),
        },
    )

# Create your views here.

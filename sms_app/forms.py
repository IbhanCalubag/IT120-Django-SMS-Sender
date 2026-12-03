import os
import re

from django import forms


class SmsForm(forms.Form):
    recipient = forms.CharField(
        max_length=32,
        label="Recipient phone number",
        help_text="Use international format, for example +639171234567.",
        widget=forms.TextInput(
            attrs={
                "placeholder": "+639171234567",
                "class": "form-control",
            }
        ),
    )
    message = forms.CharField(
        max_length=1600,
        label="Message",
        widget=forms.Textarea(
            attrs={
                "rows": 5,
                "maxlength": "1600",
                "placeholder": "Type your SMS message...",
                "class": "form-control",
            }
        ),
    )

    def clean_recipient(self):
        recipient = self.cleaned_data["recipient"].strip()

        if not re.fullmatch(r"\+[1-9]\d{7,14}", recipient):
            raise forms.ValidationError(
                "Enter a valid international phone number starting with +."
            )

        if os.getenv("SMS_PROVIDER", "mock").lower() == "unisms":
            if not re.fullmatch(r"\+639[0-9]{9}", recipient):
                raise forms.ValidationError(
                    "Enter a Philippine mobile number starting with +639."
                )

        return recipient

    def clean_message(self):
        message = self.cleaned_data["message"].strip()

        if not message:
            raise forms.ValidationError("Message cannot be empty.")

        if os.getenv("SMS_PROVIDER", "mock").lower() == "unisms":
            if not 10 <= len(message) <= 670:
                raise forms.ValidationError(
                    "UniSMS requires 10 to 670 characters."
                )

        return message

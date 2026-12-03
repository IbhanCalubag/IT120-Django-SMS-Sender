from django.db import models


class SmsAttempt(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        FAILED = "failed", "Failed"

    recipient = models.CharField(max_length=32)
    message = models.TextField(max_length=1600)
    status = models.CharField(max_length=16, choices=Status.choices)
    provider_sid = models.CharField(max_length=64, blank=True)
    provider_status = models.CharField(max_length=32, blank=True)
    result_detail = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.recipient} - {self.status}"

# Create your models here.

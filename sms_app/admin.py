from django.contrib import admin

from .models import SmsAttempt


@admin.register(SmsAttempt)
class SmsAttemptAdmin(admin.ModelAdmin):
    list_display = ("recipient", "status", "provider_status", "created_at")
    list_filter = ("status", "provider_status")
    search_fields = ("recipient", "provider_sid")

from django.contrib import admin

from .models import JobSearchCache


@admin.register(JobSearchCache)
class JobSearchCacheAdmin(admin.ModelAdmin):
    list_display = ("cache_key", "consultado_em", "expires_at")
    ordering = ("-consultado_em",)

from django.contrib import admin

from .models import CandidateProfile


@admin.register(CandidateProfile)
class CandidateProfileAdmin(admin.ModelAdmin):
    list_display = ("id", "nome", "email", "area_nome", "is_draft", "owner_id", "updated_at")
    list_filter = ("is_draft", "area_nome")
    search_fields = ("nome", "email", "owner_id")

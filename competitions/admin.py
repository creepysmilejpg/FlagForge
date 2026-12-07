from django.contrib import admin
from .forms import ChallengeAdminForm
from .models import Challenge, Submission


@admin.register(Challenge)
class ChallengeAdmin(admin.ModelAdmin):
    form = ChallengeAdminForm
    list_display = ("title", "category", "points", "is_published")
    list_filter = ("category", "is_published")
    search_fields = ("title", "description")
    ordering = ("category", "title")


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ("player", "challenge", "is_correct", "submitted_at")
    list_filter = ("is_correct", "challenge")
    search_fields = ("player__username", "challenge__title")
    readonly_fields = ("player", "challenge", "submitted_at", "is_correct")
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

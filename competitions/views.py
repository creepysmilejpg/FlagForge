from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import check_password
from django.db import IntegrityError, transaction
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import FlagSubmissionForm
from .models import Challenge, Submission


def challenge_list(request):
    challenges = Challenge.objects.filter(is_published=True).order_by("category", "title")
    solved_ids = set()
    if request.user.is_authenticated:
        solved_ids = set(
            Submission.objects.filter(
                player=request.user, is_correct=True
            ).values_list("challenge_id", flat=True)
        )
    return render(
        request,
        "challenge_list.html",
        {"challenges": challenges, "solved_ids": solved_ids},
    )


@login_required
def challenge_detail(request, challenge_id):
    challenge = get_object_or_404(
        Challenge, pk=challenge_id, is_published=True
    )
    already_solved = Submission.objects.filter(
        player=request.user, challenge=challenge, is_correct=True
    ).exists()

    recent_attempts = Submission.objects.filter(
        player=request.user,
        challenge=challenge,
        is_correct=False,
        submitted_at__gte=timezone.now() - timedelta(
            seconds=settings.FLAG_RATE_LIMIT_WINDOW_SECONDS
        ),
    ).count()
    remaining_attempts = max(
        0, settings.FLAG_RATE_LIMIT_MAX_ATTEMPTS - recent_attempts
    )
    form = FlagSubmissionForm()

    if request.method == "POST":
        if already_solved:
            messages.info(request, "You have already solved this challenge.")
            return redirect("challenge_detail", challenge_id=challenge.pk)

        if remaining_attempts <= 0:
            messages.error(
                request,
                "Too many incorrect attempts. Please wait before trying again.",
            )
            return redirect("challenge_detail", challenge_id=challenge.pk)

        form = FlagSubmissionForm(request.POST)
        if form.is_valid():
            submitted_flag = form.cleaned_data["flag"]
            correct = check_password(submitted_flag, challenge.flag_hash)

            try:
                with transaction.atomic():
                    Submission.objects.create(
                        player=request.user,
                        challenge=challenge,
                        is_correct=correct,
                    )
            except IntegrityError:
                # Handles simultaneous successful submissions safely.
                messages.info(request, "You have already solved this challenge.")
                return redirect("challenge_detail", challenge_id=challenge.pk)

            if correct:
                messages.success(request, "Correct flag! Points have been added to your score.")
            else:
                messages.error(request, "Incorrect flag.")
            return redirect("challenge_detail", challenge_id=challenge.pk)

    return render(
        request,
        "challenge_detail.html",
        {
            "challenge": challenge,
            "form": form,
            "already_solved": already_solved,
            "remaining_attempts": remaining_attempts,
        },
    )


def leaderboard(request):
    players = (
        Submission.objects.filter(is_correct=True)
        .values("player__username")
        .annotate(
            score=Sum("challenge__points"),
            solved=Count("challenge_id"),
        )
        .order_by("-score", "player__username")
    )
    return render(request, "leaderboard.html", {"players": players})

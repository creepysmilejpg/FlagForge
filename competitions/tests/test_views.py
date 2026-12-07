from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password
from django.test import Client, TestCase
from django.urls import reverse

from competitions.models import Challenge, Submission


class FlagForgeViewTests(TestCase):
    def setUp(self):
        self.player = User.objects.create_user(
            username="player1", password="StrongPass123!"
        )
        self.challenge = Challenge.objects.create(
            title="Intro Challenge",
            description="Find the flag.",
            category="General",
            points=100,
            flag_hash=make_password("flag{correct}"),
            is_published=True,
        )
        self.detail_url = reverse(
            "challenge_detail", args=[self.challenge.pk]
        )

    def test_challenge_list_shows_published_challenges(self):
        Challenge.objects.create(
            title="Hidden", description="Hidden", category="Web",
            points=50, flag_hash=make_password("flag{hidden}"),
            is_published=False,
        )
        response = self.client.get(reverse("challenge_list"))
        self.assertContains(response, "Intro Challenge")
        self.assertNotContains(response, "Hidden")

    def test_challenge_detail_requires_login(self):
        response = self.client.get(self.detail_url)
        self.assertRedirects(
            response, f"{reverse('login')}?next={self.detail_url}"
        )

    def test_unpublished_challenge_returns_404(self):
        self.challenge.is_published = False
        self.challenge.save()
        self.client.force_login(self.player)
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, 404)

    def test_correct_flag_creates_successful_submission(self):
        self.client.force_login(self.player)
        response = self.client.post(
            self.detail_url, {"flag": "flag{correct}"}
        )
        self.assertRedirects(response, self.detail_url)
        self.assertEqual(
            Submission.objects.filter(
                player=self.player, challenge=self.challenge, is_correct=True
            ).count(),
            1,
        )

    def test_incorrect_flag_is_recorded_as_incorrect(self):
        self.client.force_login(self.player)
        response = self.client.post(
            self.detail_url, {"flag": "flag{wrong}"}
        )
        self.assertRedirects(response, self.detail_url)
        submission = Submission.objects.get()
        self.assertFalse(submission.is_correct)

    def test_successful_solve_cannot_be_repeated(self):
        self.client.force_login(self.player)
        self.client.post(self.detail_url, {"flag": "flag{correct}"})
        self.client.post(self.detail_url, {"flag": "flag{correct}"})
        self.assertEqual(
            Submission.objects.filter(
                player=self.player, challenge=self.challenge, is_correct=True
            ).count(),
            1,
        )

    def test_rate_limit_blocks_sixth_wrong_attempt(self):
        self.client.force_login(self.player)
        for _ in range(5):
            self.client.post(self.detail_url, {"flag": "wrong"})
        self.client.post(self.detail_url, {"flag": "wrong"})
        self.assertEqual(Submission.objects.count(), 5)
        response = self.client.get(self.detail_url)
        self.assertContains(response, "reached the incorrect-attempt limit")

    def test_leaderboard_includes_solved_player_and_score(self):
        self.client.force_login(self.player)
        self.client.post(self.detail_url, {"flag": "flag{correct}"})
        response = self.client.get(reverse("leaderboard"))
        self.assertContains(response, "player1")
        self.assertContains(response, "100")
        self.assertContains(response, "1")

    def test_csrf_protection_rejects_post_without_token(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.player)
        response = csrf_client.post(self.detail_url, {"flag": "flag{correct}"})
        self.assertEqual(response.status_code, 403)

    def test_flag_is_not_displayed_in_challenge_page(self):
        self.client.force_login(self.player)
        response = self.client.get(self.detail_url)
        self.assertNotContains(response, "flag{correct}")

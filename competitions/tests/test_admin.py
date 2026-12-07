from django.contrib.auth.models import User
from django.contrib.auth.hashers import check_password
from django.test import TestCase
from django.urls import reverse

from competitions.forms import ChallengeAdminForm
from competitions.models import Challenge


class ChallengeAdminTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_superuser(
            username="admin", email="admin@example.com", password="StrongPass123!"
        )
        self.player = User.objects.create_user(
            username="player", password="StrongPass123!"
        )

    def test_player_cannot_access_admin(self):
        self.client.force_login(self.player)
        response = self.client.get(reverse("admin:index"))
        self.assertEqual(response.status_code, 302)

    def test_staff_can_access_admin(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse("admin:index"))
        self.assertEqual(response.status_code, 200)

    def test_challenge_admin_form_hashes_new_flag(self):
        form = ChallengeAdminForm(data={
            "title": "New Challenge",
            "description": "Description",
            "category": "Web",
            "points": 100,
            "is_published": True,
            "flag": "flag{secret}",
        })
        self.assertTrue(form.is_valid(), form.errors)
        challenge = form.save()
        self.assertNotEqual(challenge.flag_hash, "flag{secret}")
        self.assertTrue(check_password("flag{secret}", challenge.flag_hash))

    def test_editing_challenge_with_blank_flag_preserves_hash(self):
        from django.contrib.auth.hashers import make_password
        old_hash = make_password("flag{old}")
        challenge = Challenge.objects.create(
            title="Existing",
            description="Description",
            category="Web",
            points=100,
            flag_hash=old_hash,
        )
        form = ChallengeAdminForm(
            data={
                "title": "Existing Updated",
                "description": "Updated description",
                "category": "Web",
                "points": 150,
                "is_published": True,
                "flag": "",
            },
            instance=challenge,
        )
        self.assertTrue(form.is_valid(), form.errors)
        updated = form.save()
        self.assertEqual(updated.flag_hash, old_hash)

    def test_invalid_points_are_rejected(self):
        form = ChallengeAdminForm(data={
            "title": "Bad Challenge",
            "description": "Description",
            "category": "Web",
            "points": 0,
            "is_published": True,
            "flag": "flag{secret}",
        })
        self.assertFalse(form.is_valid())
        self.assertIn("points", form.errors)

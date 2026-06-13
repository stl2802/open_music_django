from django.test import TestCase
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from apps.music.models import Genre, Track
from apps.music.serializers import TrackSerializer
from apps.users.models import CustomUser


# Create your tests here.
class TrackSerializerValidationTest(TestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(
            username="testartist", email="artist@test.com", password="testpass123", is_artist=True
        )

    def test_valid_track_data(self):
        """Валидные данные должны пройти валидацию"""
        data = {"title": "Test Track", "artist": self.user.id, "status": "published"}
        serializer = TrackSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        self.assertEqual(serializer.validated_data["title"], "Test Track")

    def test_track_without_title(self):
        """Трек без title не должен пройти валидацию"""
        data = {
            "artist": self.user.id,
        }
        serializer = TrackSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("title", serializer.errors)

    def test_track_title_too_long(self):
        """Слишком длинный title не должен пройти"""
        data = {
            "title": "a" * 201,
            "artist": self.user.id,
        }
        serializer = TrackSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("title", serializer.errors)

    def test_track_creation_via_serializer(self):
        """Создание трека через сериализатор"""
        data = {
            "title": "New Track",
            "artist": self.user.id,
        }
        serializer = TrackSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        track = serializer.save()
        self.assertEqual(track.title, "New Track")
        self.assertEqual(track.artist, self.user)


class TrackFilteringTest(APITestCase):
    def setUp(self):
        self.user1 = CustomUser.objects.create_user(
            username="artist1", email="artist1@test.com", password="testpass123", is_artist=True
        )
        self.user2 = CustomUser.objects.create_user(
            username="artist2", email="artist2@test.com", password="testpass123", is_artist=True
        )

        self.genre_rock = Genre.objects.create(name="Rock", slug="rock")
        self.genre_jazz = Genre.objects.create(name="Jazz", slug="jazz")
        self.genre_pop = Genre.objects.create(name="Pop", slug="pop")

        self.track1 = Track.objects.create(
            title="Rock Song 1", artist=self.user1, genre=self.genre_rock, status="published"
        )
        self.track2 = Track.objects.create(
            title="Rock Song 2", artist=self.user1, genre=self.genre_rock, status="published"
        )

        self.track3 = Track.objects.create(
            title="Jazz Song 1", artist=self.user2, genre=self.genre_jazz, status="published"
        )

        self.track4 = Track.objects.create(title="Pop Song 1", artist=self.user1, genre=self.genre_pop, status="draft")

        self.track5 = Track.objects.create(
            title="Rock Song 3", artist=self.user2, genre=self.genre_rock, status="published"
        )

        self.url = reverse("tracks-list")

    def test_filter_tracks_by_genre(self):
        """Фильтрация треков по жанру"""
        response = self.client.get(self.url, {"genre": "Rock"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 3)

        titles = [track["title"] for track in response.data["results"]]
        self.assertIn("Rock Song 1", titles)
        self.assertIn("Rock Song 2", titles)
        self.assertIn("Rock Song 3", titles)
        self.assertNotIn("Jazz Song 1", titles)

    def test_filter_tracks_by_artist(self):
        """Фильтрация треков по артисту"""
        response = self.client.get(self.url, {"artist": "artist1"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 3)

        for track in response.data["results"]:
            self.assertEqual(track["artist"], self.user1.id)

    def test_filter_tracks_by_genre_and_artist(self):
        """Фильтрация треков по жанру И артисту одновременно"""
        response = self.client.get(self.url, {"genre": "Rock", "artist": "artist1"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)

        titles = [track["title"] for track in response.data["results"]]
        self.assertIn("Rock Song 1", titles)
        self.assertIn("Rock Song 2", titles)
        self.assertNotIn("Rock Song 3", titles)

    def test_filter_tracks_by_status(self):
        """Фильтрация треков по статусу публикации"""
        response = self.client.get(self.url, {"status": "published"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 4)

        for track in response.data["results"]:
            self.assertEqual(track["status"], "published")

        titles = [track["title"] for track in response.data["results"]]
        self.assertNotIn("Pop Song 1", titles)

    def test_search_tracks_by_title(self):
        """Поиск треков по названию"""
        response = self.client.get(self.url, {"search": "Jazz"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["title"], "Jazz Song 1")

from django.test import TestCase
from apps.music.serializers import TrackSerializer
from apps.users.models import CustomUser

# Create your tests here.
class TrackSerializerValidationTest(TestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(
            username='testartist',
            email='artist@test.com',
            password='testpass123',
            is_artist=True
        )
    
    def test_valid_track_data(self):
        """Валидные данные должны пройти валидацию"""
        data = {
            'title': 'Test Track',
            'artist': self.user.id,
            'status': 'published'
        }
        serializer = TrackSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        self.assertEqual(serializer.validated_data['title'], 'Test Track')
    
    def test_track_without_title(self):
        """Трек без title не должен пройти валидацию"""
        data = {
            'artist': self.user.id,
        }
        serializer = TrackSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('title', serializer.errors)
    
    def test_track_title_too_long(self):
        """Слишком длинный title не должен пройти"""
        data = {
            'title': 'a' * 201,
            'artist': self.user.id,
        }
        serializer = TrackSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('title', serializer.errors)
    
    def test_track_creation_via_serializer(self):
        """Создание трека через сериализатор"""
        data = {
            'title': 'New Track',
            'artist': self.user.id,
        }
        serializer = TrackSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        track = serializer.save()
        self.assertEqual(track.title, 'New Track')
        self.assertEqual(track.artist, self.user)
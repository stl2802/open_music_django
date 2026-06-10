from rest_framework.test import APITestCase
from rest_framework import status
from django.urls import reverse
from apps.users.models import CustomUser
from apps.playlists.models import Playlist
from apps.music.models import Track

class PlaylistViewSetTest(APITestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(
            username='testuser',
            email='test@test.com',
            password='testpass123'
        )
        self.client.force_authenticate(user=self.user)
        
        self.url = reverse('playlists-list')
    
    def test_create_playlist_success(self):
        """POST-запрос для создания плейлиста"""
        data = {
            'title': 'My Awesome Playlist',
            'description': 'Test description',
            'is_public': True
        }
        response = self.client.post(self.url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Playlist.objects.filter(owner=self.user).exists(), True)
        
        playlist = Playlist.objects.get(owner=self.user)
        self.assertEqual(playlist.title, 'My Awesome Playlist')
        self.assertEqual(playlist.owner, self.user)
        self.assertTrue(playlist.is_public)
        
        self.assertIn('playlist', response.data)
        self.assertEqual(response.data['playlist']['title'], 'My Awesome Playlist')
    
    def test_create_playlist_without_auth(self):
        """Неавторизованный пользователь не может создать плейлист"""
        self.client.force_authenticate(user=None)
        
        data = {'title': 'Test Playlist'}
        response = self.client.post(self.url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(Playlist.objects.count(), 0)
    
    def test_create_playlist_without_name(self):
        """Создание плейлиста без обязательного поля title"""
        data = {
            'description': 'Only description',
            'is_public': True
        }
        response = self.client.post(self.url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('title', response.data)
        self.assertEqual(Playlist.objects.count(), 0)
    
    def test_create_playlist_with_tracks(self):
        """Создание плейлиста с треками"""
        track1 = Track.objects.create(title='Track 1', artist=self.user, status='published')
        track2 = Track.objects.create(title='Track 2', artist=self.user, status='published')
        
        data = {
            'title': 'Playlist with tracks',
            'tracks': [track1.id, track2.id]
        }
        response = self.client.post(self.url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        
        playlist = Playlist.objects.first()
        self.assertEqual(playlist.tracks.count(), 2)
        
        playlist_track_ids = set(playlist.tracks.values_list('track_id', flat=True))
        self.assertIn(track1.id, playlist_track_ids)
        self.assertIn(track2.id, playlist_track_ids)
    
    def test_create_playlist_with_invalid_track_id(self):
        """Создание плейлиста с несуществующим треком"""
        data = {
            'title': 'Bad Playlist',
            'tracks': [99999]
        }
        response = self.client.post(self.url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        playlist = Playlist.objects.first()
        self.assertEqual(playlist.tracks.count(), 0)
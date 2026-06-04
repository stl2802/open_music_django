from rest_framework import serializers
from .models import Track, Album, Genre

class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ['id', 'name', 'slug', 'description']

class TrackSerializer(serializers.ModelSerializer):
    artist_name = serializers.CharField(source='artist.username', read_only=True)
    genre_name = serializers.CharField(source='genre.name', read_only=True)
    
    class Meta:
        model = Track
        fields = ['id', 'title', 'artist_name', 'genre_name', 'duration', 'release_date']
        read_only_fields = ['id']

class AlbumSerializer(serializers.ModelSerializer):
    tracks = TrackSerializer(many=True, read_only=True)
    
    class Meta:
        model = Album
        fields = ['id', 'title', 'artist', 'release_date', 'tracks']

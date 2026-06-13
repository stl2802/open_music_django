from django.db.models import Count, Q

import django_filters

from .models import Album, Track


class TrackFilter(django_filters.FilterSet):
    title = django_filters.CharFilter(lookup_expr="icontains", label="Название трека")
    artist = django_filters.CharFilter(field_name="artist__username", lookup_expr="icontains", label="Артист")
    genre = django_filters.CharFilter(field_name="genre__name", lookup_expr="iexact", label="Жанр")
    status = django_filters.ChoiceFilter(
        choices=[("draft", "Черновик"), ("published", "Опубликовано")], label="Статус"
    )
    is_explicit = django_filters.BooleanFilter(label="Explicit контент")

    release_date_from = django_filters.DateFilter(field_name="release_date", lookup_expr="gte", label="Дата релиза от")
    release_date_to = django_filters.DateFilter(field_name="release_date", lookup_expr="lte", label="Дата релиза до")

    duration_min = django_filters.NumberFilter(
        field_name="duration", lookup_expr="gte", label="Минимальная длительность (сек)"
    )
    duration_max = django_filters.NumberFilter(
        field_name="duration", lookup_expr="lte", label="Максимальная длительность (сек)"
    )

    bitrate_min = django_filters.NumberFilter(field_name="bitrate", lookup_expr="gte", label="Минимальный битрейт")
    bitrate_max = django_filters.NumberFilter(field_name="bitrate", lookup_expr="lte", label="Максимальный битрейт")

    search = django_filters.CharFilter(method="filter_search", label="Поиск")

    ordering = django_filters.OrderingFilter(
        fields=(
            ("created_at", "created_at"),
            ("release_date", "release_date"),
            ("title", "title"),
            ("duration", "duration"),
        ),
        field_labels={
            "created_at": "Дата создания",
            "release_date": "Дата релиза",
            "title": "Название",
            "duration": "Длительность",
        },
    )

    class Meta:
        model = Track
        fields = ["title", "artist", "genre", "status", "is_explicit"]

    def filter_search(self, queryset, name, value):
        return queryset.filter(
            Q(title__icontains=value)
            | Q(artist__username__icontains=value)
            | Q(album__title__icontains=value)
            | Q(genre__name__icontains=value)
        )


class AlbumFilter(django_filters.FilterSet):
    title = django_filters.CharFilter(lookup_expr="icontains", label="Название альбома")
    artist = django_filters.CharFilter(field_name="artist__username", lookup_expr="icontains", label="Артист")
    group = django_filters.CharFilter(field_name="group__name", lookup_expr="icontains", label="Группа")
    genre = django_filters.CharFilter(field_name="genre__name", lookup_expr="iexact", label="Жанр")

    release_date_from = django_filters.DateFilter(field_name="release_date", lookup_expr="gte", label="Дата релиза от")
    release_date_to = django_filters.DateFilter(field_name="release_date", lookup_expr="lte", label="Дата релиза до")

    has_cover = django_filters.BooleanFilter(
        field_name="cover", lookup_expr="isnull", exclude=True, label="С обложкой"
    )

    min_tracks = django_filters.NumberFilter(method="filter_min_tracks", label="Минимум треков")
    max_tracks = django_filters.NumberFilter(method="filter_max_tracks", label="Максимум треков")

    search = django_filters.CharFilter(method="filter_search", label="Поиск")

    ordering = django_filters.OrderingFilter(
        fields=(
            ("created_at", "created_at"),
            ("release_date", "release_date"),
            ("title", "title"),
        ),
        field_labels={
            "created_at": "Дата создания",
            "release_date": "Дата релиза",
            "title": "Название",
        },
    )

    class Meta:
        model = Album
        fields = ["title", "artist", "group", "genre"]

    def filter_search(self, queryset, name, value):
        return queryset.filter(
            Q(title__icontains=value)
            | Q(artist__username__icontains=value)
            | Q(group__name__icontains=value)
            | Q(genre__name__icontains=value)
        )

    def filter_min_tracks(self, queryset, name, value):
        return queryset.annotate(track_count=Count("tracks")).filter(track_count__gte=value)

    def filter_max_tracks(self, queryset, name, value):
        return queryset.annotate(track_count=Count("tracks")).filter(track_count__lte=value)

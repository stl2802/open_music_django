from django.db.models import Count, Q

from django_filters.filters import BooleanFilter, CharFilter, ChoiceFilter, DateFilter, NumberFilter, OrderingFilter
from django_filters.filterset import FilterSet

from .models import Album, Track


class TrackFilter(FilterSet):
    title = CharFilter(lookup_expr="icontains", label="Название трека")
    artist = CharFilter(field_name="artist__username", lookup_expr="icontains", label="Артист")
    genre = CharFilter(field_name="genre__name", lookup_expr="iexact", label="Жанр")
    status = ChoiceFilter(choices=[("draft", "Черновик"), ("published", "Опубликовано")], label="Статус")
    is_explicit = BooleanFilter(label="Explicit контент")

    release_date_from = DateFilter(field_name="release_date", lookup_expr="gte", label="Дата релиза от")
    release_date_to = DateFilter(field_name="release_date", lookup_expr="lte", label="Дата релиза до")

    duration_min = NumberFilter(field_name="duration", lookup_expr="gte", label="Минимальная длительность (сек)")
    duration_max = NumberFilter(field_name="duration", lookup_expr="lte", label="Максимальная длительность (сек)")

    bitrate_min = NumberFilter(field_name="bitrate", lookup_expr="gte", label="Минимальный битрейт")
    bitrate_max = NumberFilter(field_name="bitrate", lookup_expr="lte", label="Максимальный битрейт")

    search = CharFilter(method="filter_search", label="Поиск")

    ordering = OrderingFilter(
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


class AlbumFilter(FilterSet):
    title = CharFilter(lookup_expr="icontains", label="Название альбома")
    artist = CharFilter(field_name="artist__username", lookup_expr="icontains", label="Артист")
    group = CharFilter(field_name="group__name", lookup_expr="icontains", label="Группа")
    genre = CharFilter(field_name="genre__name", lookup_expr="iexact", label="Жанр")

    release_date_from = DateFilter(field_name="release_date", lookup_expr="gte", label="Дата релиза от")
    release_date_to = DateFilter(field_name="release_date", lookup_expr="lte", label="Дата релиза до")

    has_cover = BooleanFilter(field_name="cover", lookup_expr="isnull", exclude=True, label="С обложкой")

    min_tracks = NumberFilter(method="filter_min_tracks", label="Минимум треков")
    max_tracks = NumberFilter(method="filter_max_tracks", label="Максимум треков")

    search = CharFilter(method="filter_search", label="Поиск")

    ordering = OrderingFilter(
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

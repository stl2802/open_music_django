from django_filters import filterset

from .models import FavoriteTrack


class FavoriteTrackFilter(filterset.FilterSet):
    added_at_from = filterset.DateTimeFilter(field_name="added_at", lookup_expr="gte", label="Добавлено от")
    added_at_to = filterset.DateTimeFilter(field_name="added_at", lookup_expr="lte", label="Добавлено до")

    class Meta:
        model = FavoriteTrack
        fields = ["user", "track"]

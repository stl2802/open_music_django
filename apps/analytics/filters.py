from django_filters import filterset

from .models import PlaybackSession


class PlaybackSessionFilter(filterset.FilterSet):
    started_at_from = filterset.DateTimeFilter(field_name="started_at", lookup_expr="gte", label="Начало от")
    started_at_to = filterset.DateTimeFilter(field_name="started_at", lookup_expr="lte", label="Начало до")
    source = filterset.CharFilter(field_name="source", lookup_expr="iexact", label="Источник")

    class Meta:
        model = PlaybackSession
        fields = ["user", "track", "completed", "source"]

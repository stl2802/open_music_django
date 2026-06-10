from django.urls import path
from .views import SiteSettingsViewSet

urlpatterns = [
    path('', SiteSettingsViewSet.as_view({
        'get': 'retrieve',
        'put': 'update',
        'patch': 'partial_update'
    }), name='site-settings'),
]

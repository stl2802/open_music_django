from django.db.models.signals import post_migrate
from django.dispatch import receiver
from django.db import connection


@receiver(post_migrate)
def create_default_site_settings(sender, **kwargs):
    if sender.name == 'apps.core':
        from .models import SiteSettings
        
        # Проверяем что таблица существует
        table_names = connection.introspection.table_names()
        if 'core_sitesettings' in table_names:
            SiteSettings.load()

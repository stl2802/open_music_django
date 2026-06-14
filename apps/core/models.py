from django.db import models


class SiteSettings(models.Model):
    site_name = models.CharField(max_length=200, default="Open Music", verbose_name="Название сайта")
    site_description = models.TextField(blank=True, verbose_name="Описание сайта")
    site_logo = models.ImageField(upload_to="settings/", blank=True, null=True, verbose_name="Логотип")
    company_name = models.CharField(max_length=200, blank=True, verbose_name="Название компании")
    company_description = models.TextField(blank=True, verbose_name="О компании")
    company_address = models.TextField(blank=True, verbose_name="Адрес компании")

    contact_email = models.EmailField(blank=True, verbose_name="Email для связи")
    support_email = models.EmailField(blank=True, verbose_name="Email поддержки")
    contact_phone = models.CharField(max_length=20, blank=True, verbose_name="Телефон")
    facebook_url = models.URLField(blank=True, verbose_name="Facebook")
    twitter_url = models.URLField(blank=True, verbose_name="Twitter")
    instagram_url = models.URLField(blank=True, verbose_name="Instagram")
    youtube_url = models.URLField(blank=True, verbose_name="YouTube")

    privacy_policy_url = models.URLField(blank=True, verbose_name="Политика конфиденциальности")
    terms_of_service_url = models.URLField(blank=True, verbose_name="Условия использования")

    maintenance_mode = models.BooleanField(default=False, verbose_name="Режим обслуживания")
    maintenance_message = models.TextField(blank=True, verbose_name="Сообщение при обслуживании")

    max_upload_size_mb = models.IntegerField(default=50, verbose_name="Максимальный размер загрузки (МБ)")
    max_playlist_tracks = models.IntegerField(default=500, verbose_name="Максимальное количество треков в плейлисте")

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Настройки сайта"
        verbose_name_plural = "Настройки сайта"

    def __str__(self):
        return f"Настройки сайта: {self.site_name}"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        pass

    @classmethod
    def load(cls):
        obj, created = cls.objects.get_or_create(
            pk=1,
            defaults={
                "site_name": "Open Music",
                "site_description": "Платформа для прослушивания музыки",
                "company_name": "Open Music Inc.",
                "company_description": "Музыкальный стриминговый сервис",
                "contact_email": "contact@openmusic.com",
                "support_email": "support@openmusic.com",
                "maintenance_message": "Сайт находится на техническом обслуживании. Скоро вернемся!",
            },
        )
        return obj

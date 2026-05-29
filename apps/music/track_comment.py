class TrackComment(models.Model):
    track = models.ForeignKey(Track, on_delete=models.CASCADE, verbose_name='Трек')
    comment = models.ForeignKey('users.Comment', on_delete=models.CASCADE, verbose_name='Комментарий')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')

    class Meta:
        verbose_name = 'Комментарий к треку'
        verbose_name_plural = 'Комментарии к трекам'
        unique_together = ['track', 'comment']
        ordering = ['-created_at']

    def __str__(self):
        return f'Комментарий к {self.track.title}'
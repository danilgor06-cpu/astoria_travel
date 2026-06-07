from django.db import models
from django.urls import reverse


class NewsArticle(models.Model):
    title = models.CharField('Заголовок', max_length=255)
    slug = models.SlugField('Слаг', max_length=280, unique=True)
    excerpt = models.CharField('Кратко', max_length=400, blank=True)
    body = models.TextField('Текст')
    published_at = models.DateTimeField('Дата публикации')
    is_published = models.BooleanField('Опубликовано', default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Новость'
        verbose_name_plural = 'Новости'
        ordering = ('-published_at',)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('news:detail', kwargs={'slug': self.slug})

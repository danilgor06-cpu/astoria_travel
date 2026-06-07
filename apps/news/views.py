from django.shortcuts import get_object_or_404, render

from .models import NewsArticle


def article_detail(request, slug):
    article = get_object_or_404(
        NewsArticle.objects.filter(is_published=True),
        slug=slug,
    )
    return render(
        request,
        'news/article_detail.html',
        {'article': article},
    )

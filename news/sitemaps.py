"""
Sitemap configuration for SEO
"""
from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from django.db import models
from .models import Article, Category


class ArticleSitemap(Sitemap):
    """Sitemap for articles."""
    changefreq = 'daily'
    priority = 0.9
    
    def items(self):
        return Article.objects.all().order_by('-published_at')
    
    def lastmod(self, obj):
        return obj.updated_at or obj.published_at
    
    def location(self, obj):
        return obj.get_absolute_url()
    
    def priority(self, obj):
        """Higher priority for featured articles."""
        if obj.is_featured:
            return 1.0
        return 0.9


class CategorySitemap(Sitemap):
    """Sitemap for categories."""
    changefreq = 'daily'
    priority = 0.7
    
    def items(self):
        return Category.objects.annotate(
            article_count=models.Count('articles')
        ).filter(article_count__gt=0).order_by('-article_count')
    
    def lastmod(self, obj):
        """Return the latest article update time for this category."""
        latest_article = obj.articles.order_by('-updated_at').first()
        if latest_article:
            return latest_article.updated_at or latest_article.published_at
        return None
    
    def location(self, obj):
        return obj.get_absolute_url()


class StaticViewSitemap(Sitemap):
    """Sitemap for static pages."""
    changefreq = 'weekly'
    priority = 0.5
    
    def items(self):
        return ['homepage', 'search']
    
    def location(self, item):
        return reverse(item)


"""
Django models for the news aggregator.
"""
from django.db import models
from django.utils.text import slugify
from django.urls import reverse
from django.utils import timezone
from django.core.validators import URLValidator


class Category(models.Model):
    """Category model for organizing articles."""
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('category_detail', kwargs={'slug': self.slug})


class NewsSource(models.Model):
    """News source model."""
    SOURCE_TYPES = [
        ('rss', 'RSS Feed'),
        ('api', 'API'),
        ('scraper', 'HTML Scraper'),
    ]

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    source_type = models.CharField(max_length=20, choices=SOURCE_TYPES, default='rss')
    rss_url = models.URLField(max_length=500, blank=True, null=True, validators=[URLValidator()])
    api_url = models.URLField(max_length=500, blank=True, null=True, validators=[URLValidator()])
    api_key = models.CharField(max_length=200, blank=True, null=True)
    scraper_url = models.URLField(max_length=500, blank=True, null=True, validators=[URLValidator()])
    website_url = models.URLField(max_length=500, blank=True, null=True)
    country = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    priority = models.IntegerField(default=0, help_text="Higher priority sources are scraped first")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-priority', 'name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('source_detail', kwargs={'slug': self.slug})


class Article(models.Model):
    """Article model for storing news articles."""
    title = models.CharField(max_length=500)
    slug = models.SlugField(max_length=500, blank=True)
    summary = models.TextField(blank=True)
    full_text = models.TextField(blank=True)
    image_url = models.URLField(max_length=1000, blank=True, null=True)
    source = models.ForeignKey(NewsSource, on_delete=models.CASCADE, related_name='articles')
    source_url = models.URLField(max_length=1000, unique=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='articles')
    countries = models.CharField(max_length=500, blank=True, help_text="Comma-separated list of countries")
    published_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_featured = models.BooleanField(default=False)
    view_count = models.IntegerField(default=0)

    class Meta:
        ordering = ['-published_at', '-created_at']
        indexes = [
            models.Index(fields=['-published_at']),
            models.Index(fields=['category']),
            models.Index(fields=['source']),
            models.Index(fields=['slug']),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)
            slug = base_slug
            counter = 1
            while Article.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('article_detail', kwargs={'slug': self.slug})

    def increment_view_count(self):
        """Increment view count."""
        self.view_count += 1
        self.save(update_fields=['view_count'])


class ScrapeLog(models.Model):
    """Log model for tracking scraping operations."""
    STATUS_CHOICES = [
        ('success', 'Success'),
        ('error', 'Error'),
        ('partial', 'Partial Success'),
    ]

    source = models.ForeignKey(NewsSource, on_delete=models.CASCADE, related_name='scrape_logs')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    articles_found = models.IntegerField(default=0)
    articles_added = models.IntegerField(default=0)
    articles_skipped = models.IntegerField(default=0)
    error_message = models.TextField(blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.FloatField(null=True, blank=True)

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f"{self.source.name} - {self.status} - {self.started_at}"


class SiteVisit(models.Model):
    """Model to track site visits for analytics."""
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField(blank=True)
    referer = models.URLField(max_length=500, blank=True, null=True)
    path = models.CharField(max_length=500)
    country = models.CharField(max_length=100, blank=True, db_index=True)
    region = models.CharField(max_length=100, blank=True, db_index=True)
    city = models.CharField(max_length=100, blank=True)
    is_bot = models.BooleanField(default=False)
    visited_at = models.DateTimeField(auto_now_add=True, db_index=True)
    session_id = models.CharField(max_length=100, blank=True, db_index=True)

    class Meta:
        ordering = ['-visited_at']
        indexes = [
            models.Index(fields=['-visited_at', 'country']),
            models.Index(fields=['-visited_at', 'region']),
            models.Index(fields=['visited_at', 'country']),
            models.Index(fields=['visited_at', 'region']),
        ]

    def __str__(self):
        return f"{self.ip_address} - {self.visited_at} - {self.country}"

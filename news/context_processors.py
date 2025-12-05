"""
Context processors for news app
"""
from django.db.models import Count
from .models import Category


def categories(request):
    """Add categories to context."""
    # Get all categories with article count annotation
    # Ordered by article count (most popular first), then by name
    all_categories = Category.objects.annotate(
        article_count=Count('articles')
    ).order_by('-article_count', 'name')[:20]
    
    return {
        'categories': all_categories
    }


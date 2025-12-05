"""
DRF Serializers for news app
"""
from rest_framework import serializers
from .models import Article, Category, NewsSource


class CategorySerializer(serializers.ModelSerializer):
    article_count = serializers.IntegerField(source='articles.count', read_only=True)
    
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description', 'article_count', 'created_at']


class NewsSourceSerializer(serializers.ModelSerializer):
    article_count = serializers.IntegerField(source='articles.count', read_only=True)
    
    class Meta:
        model = NewsSource
        fields = ['id', 'name', 'slug', 'source_type', 'country', 'website_url', 'article_count', 'created_at']


class ArticleSerializer(serializers.ModelSerializer):
    source = NewsSourceSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    
    class Meta:
        model = Article
        fields = [
            'id', 'title', 'slug', 'summary', 'full_text', 'image_url',
            'source', 'source_url', 'category', 'countries',
            'published_at', 'created_at', 'is_featured', 'view_count'
        ]


class ArticleListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for article lists."""
    source_name = serializers.CharField(source='source.name', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True, allow_null=True)
    
    class Meta:
        model = Article
        fields = [
            'id', 'title', 'slug', 'summary', 'image_url',
            'source_name', 'source_url', 'category_name',
            'published_at', 'is_featured', 'view_count'
        ]


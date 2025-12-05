"""
DRF API Views for news app
"""
from rest_framework import viewsets, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q, Count

from .models import Article, Category, NewsSource
from .serializers import (
    ArticleSerializer, ArticleListSerializer,
    CategorySerializer, NewsSourceSerializer
)


class ArticleViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for articles."""
    queryset = Article.objects.select_related('source', 'category').all()
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'summary', 'full_text']
    ordering_fields = ['published_at', 'created_at', 'view_count']
    ordering = ['-published_at']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        category = self.request.query_params.get('category', None)
        source = self.request.query_params.get('source', None)
        is_featured = self.request.query_params.get('is_featured', None)
        
        if category:
            queryset = queryset.filter(category__slug=category)
        if source:
            queryset = queryset.filter(source__slug=source)
        if is_featured is not None:
            queryset = queryset.filter(is_featured=is_featured.lower() == 'true')
        
        return queryset
    
    def get_serializer_class(self):
        if self.action == 'list':
            return ArticleListSerializer
        return ArticleSerializer
    
    @action(detail=False, methods=['get'])
    def featured(self, request):
        """Get featured articles."""
        articles = self.queryset.filter(is_featured=True)[:10]
        serializer = self.get_serializer(articles, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def latest(self, request):
        """Get latest articles."""
        limit = int(request.query_params.get('limit', 20))
        articles = self.queryset[:limit]
        serializer = self.get_serializer(articles, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def by_country(self, request):
        """Get articles by country."""
        country = request.query_params.get('country', '')
        if not country:
            return Response({'error': 'Country parameter required'}, status=400)
        
        articles = self.queryset.filter(Q(countries__icontains=country))
        serializer = self.get_serializer(articles, many=True)
        return Response(serializer.data)


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for categories."""
    queryset = Category.objects.annotate(
        article_count=Count('articles')
    ).filter(article_count__gt=0)
    serializer_class = CategorySerializer
    lookup_field = 'slug'
    
    @action(detail=True, methods=['get'])
    def articles(self, request, slug=None):
        """Get articles in a category."""
        category = self.get_object()
        articles = Article.objects.filter(category=category).select_related('source', 'category')
        serializer = ArticleListSerializer(articles, many=True)
        return Response(serializer.data)


class NewsSourceViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for news sources."""
    queryset = NewsSource.objects.filter(is_active=True)
    serializer_class = NewsSourceSerializer
    lookup_field = 'slug'
    
    @action(detail=True, methods=['get'])
    def articles(self, request, slug=None):
        """Get articles from a source."""
        source = self.get_object()
        articles = Article.objects.filter(source=source).select_related('source', 'category')
        serializer = ArticleListSerializer(articles, many=True)
        return Response(serializer.data)


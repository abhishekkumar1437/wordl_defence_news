"""
API URL configuration for news app
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import ArticleViewSet, CategoryViewSet, NewsSourceViewSet

router = DefaultRouter()
router.register(r'articles', ArticleViewSet, basename='article')
router.register(r'categories', CategoryViewSet, basename='category')
router.register(r'sources', NewsSourceViewSet, basename='source')

urlpatterns = [
    path('', include(router.urls)),
]


"""
Celery tasks for news scraping
"""
from celery import shared_task
from django.utils import timezone
from django.core.management import call_command
import logging

from .models import NewsSource
from .services.news_ingestion import NewsIngestionService
from .services.category_assigner import CategoryAssigner

logger = logging.getLogger(__name__)


@shared_task(name='news.tasks.fetch_rss_feeds')
def fetch_rss_feeds(source_id=None):
    """
    Fetch RSS feeds from all active RSS sources or a specific source.
    
    Args:
        source_id: Optional specific source ID to fetch
    """
    ingestion_service = NewsIngestionService()
    
    if source_id:
        sources = NewsSource.objects.filter(id=source_id, source_type='rss', is_active=True)
    else:
        sources = NewsSource.objects.filter(source_type='rss', is_active=True).order_by('-priority')
    
    results = []
    for source in sources:
        try:
            logger.info(f"Fetching RSS feed from {source.name}")
            result = ingestion_service.ingest_from_source(source)
            results.append({
                'source': source.name,
                'articles_added': result['articles_added'],
                'articles_skipped': result['articles_skipped'],
            })
        except Exception as e:
            logger.error(f"Error fetching RSS feed from {source.name}: {str(e)}")
            results.append({
                'source': source.name,
                'error': str(e)
            })
    
    return results


@shared_task(name='news.tasks.fetch_api_feeds')
def fetch_api_feeds(source_id=None):
    """
    Fetch news from API sources.
    
    Args:
        source_id: Optional specific source ID to fetch
    """
    ingestion_service = NewsIngestionService()
    
    if source_id:
        sources = NewsSource.objects.filter(id=source_id, source_type='api', is_active=True)
    else:
        sources = NewsSource.objects.filter(source_type='api', is_active=True).order_by('-priority')
    
    results = []
    for source in sources:
        try:
            logger.info(f"Fetching API feed from {source.name}")
            result = ingestion_service.ingest_from_source(source)
            results.append({
                'source': source.name,
                'articles_added': result['articles_added'],
                'articles_skipped': result['articles_skipped'],
            })
        except Exception as e:
            logger.error(f"Error fetching API feed from {source.name}: {str(e)}")
            results.append({
                'source': source.name,
                'error': str(e)
            })
    
    return results


@shared_task(name='news.tasks.fetch_scraper_feeds')
def fetch_scraper_feeds(source_id=None):
    """
    Fetch news using HTML scrapers.
    
    Args:
        source_id: Optional specific source ID to fetch
    """
    ingestion_service = NewsIngestionService()
    
    if source_id:
        sources = NewsSource.objects.filter(id=source_id, source_type='scraper', is_active=True)
    else:
        sources = NewsSource.objects.filter(source_type='scraper', is_active=True).order_by('-priority')
    
    results = []
    for source in sources:
        try:
            logger.info(f"Scraping from {source.name}")
            result = ingestion_service.ingest_from_source(source)
            results.append({
                'source': source.name,
                'articles_added': result['articles_added'],
                'articles_skipped': result['articles_skipped'],
            })
        except Exception as e:
            logger.error(f"Error scraping from {source.name}: {str(e)}")
            results.append({
                'source': source.name,
                'error': str(e)
            })
    
    return results


@shared_task(name='news.tasks.daily_scrape_all')
def daily_scrape_all():
    """
    Daily task to scrape all sources and categorize articles.
    This runs once per day and scrapes all active sources.
    """
    try:
        logger.info("Starting daily scrape of all sources")
        call_command('scrape_daily')
        logger.info("Daily scrape completed successfully")
        return {'status': 'success'}
    except Exception as e:
        logger.error(f"Error in daily scrape: {str(e)}")
        return {'status': 'error', 'error': str(e)}


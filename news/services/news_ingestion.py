"""
News Ingestion Service - Main orchestrator for collecting news
"""
from django.utils import timezone
from typing import Dict
import logging

from .rss_parser import RSSParser
from .api_client import APIClient
from .html_scraper import HTMLScraper
from .category_assigner import CategoryAssigner
from ..models import Article, NewsSource, Category, ScrapeLog

logger = logging.getLogger(__name__)


class NewsIngestionService:
    """Main service for ingesting news from various sources."""

    def __init__(self):
        self.rss_parser = RSSParser()
        self.api_client = APIClient()
        self.html_scraper = HTMLScraper()
        self.category_assigner = CategoryAssigner()

    def ingest_from_source(self, source: NewsSource) -> Dict:
        """
        Ingest news from a single source.
        
        Returns:
            Dict with ingestion results
        """
        log = ScrapeLog.objects.create(
            source=source,
            status='success',
            started_at=timezone.now()
        )
        
        articles_found = 0
        articles_added = 0
        articles_skipped = 0
        errors = []
        
        try:
            if source.source_type == 'rss' and source.rss_url:
                result = self._ingest_rss(source)
            elif source.source_type == 'api' and source.api_url:
                result = self._ingest_api(source)
            elif source.source_type == 'scraper' and source.scraper_url:
                result = self._ingest_scraper(source)
            else:
                raise ValueError(f"Source {source.name} has no valid URL configured")
            
            articles_found = result.get('articles_found', 0)
            articles_added = result.get('articles_added', 0)
            articles_skipped = result.get('articles_skipped', 0)
            errors = result.get('errors', [])
            
            if errors:
                log.status = 'partial' if articles_added > 0 else 'error'
                log.error_message = '\n'.join(errors[:5])  # Limit error message length
            else:
                log.status = 'success'
            
        except Exception as e:
            logger.error(f"Error ingesting from source {source.name}: {str(e)}")
            log.status = 'error'
            log.error_message = str(e)
            errors.append(str(e))
        
        finally:
            log.articles_found = articles_found
            log.articles_added = articles_added
            log.articles_skipped = articles_skipped
            log.completed_at = timezone.now()
            duration = (log.completed_at - log.started_at).total_seconds()
            log.duration_seconds = duration
            log.save()
        
        return {
            'articles_found': articles_found,
            'articles_added': articles_added,
            'articles_skipped': articles_skipped,
            'errors': errors,
            'log': log
        }

    def _ingest_rss(self, source: NewsSource) -> Dict:
        """Ingest news from RSS feed."""
        result = self.rss_parser.parse_feed(source.rss_url)
        
        if not result.get('success'):
            return {
                'articles_found': 0,
                'articles_added': 0,
                'articles_skipped': 0,
                'errors': [result.get('error', 'Unknown error')]
            }
        
        entries = result.get('entries', [])
        articles_added = 0
        articles_skipped = 0
        
        for entry in entries:
            try:
                article_data = {
                    'title': entry.get('title', ''),
                    'summary': entry.get('summary', ''),
                    'source_url': entry.get('source_url', ''),
                    'image_url': entry.get('image_url'),
                    'published_at': entry.get('published_at'),
                    'source': source,
                }
                
                # Check for duplicates
                if Article.objects.filter(source_url=article_data['source_url']).exists():
                    articles_skipped += 1
                    continue
                
                # Create article
                article = Article.objects.create(**article_data)
                # Automatically assign category
                if hasattr(self, 'category_assigner'):
                    self.category_assigner.assign_category_to_article(article)
                articles_added += 1
                
            except Exception as e:
                logger.error(f"Error creating article from RSS entry: {str(e)}")
                articles_skipped += 1
                continue
        
        return {
            'articles_found': len(entries),
            'articles_added': articles_added,
            'articles_skipped': articles_skipped,
            'errors': []
        }

    def _ingest_api(self, source: NewsSource) -> Dict:
        """Ingest news from API."""
        result = self.api_client.fetch_news(source.api_url, source.api_key)
        
        if not result.get('success'):
            return {
                'articles_found': 0,
                'articles_added': 0,
                'articles_skipped': 0,
                'errors': [result.get('error', 'Unknown error')]
            }
        
        articles = result.get('articles', [])
        articles_added = 0
        articles_skipped = 0
        
        for article_data in articles:
            try:
                # Check for duplicates
                if Article.objects.filter(source_url=article_data.get('source_url', '')).exists():
                    articles_skipped += 1
                    continue
                
                # Create article
                article = Article.objects.create(
                    title=article_data.get('title', ''),
                    summary=article_data.get('summary', ''),
                    full_text=article_data.get('full_text', ''),
                    source_url=article_data.get('source_url', ''),
                    image_url=article_data.get('image_url'),
                    published_at=article_data.get('published_at'),
                    source=source,
                )
                # Automatically assign category
                if hasattr(self, 'category_assigner'):
                    self.category_assigner.assign_category_to_article(article)
                articles_added += 1
                
            except Exception as e:
                logger.error(f"Error creating article from API: {str(e)}")
                articles_skipped += 1
                continue
        
        return {
            'articles_found': len(articles),
            'articles_added': articles_added,
            'articles_skipped': articles_skipped,
            'errors': []
        }

    def _ingest_scraper(self, source: NewsSource) -> Dict:
        """Ingest news using HTML scraper."""
        # First, get list of article URLs
        article_urls = self.html_scraper.scrape_list_page(source.scraper_url)
        
        if not article_urls:
            return {
                'articles_found': 0,
                'articles_added': 0,
                'articles_skipped': 0,
                'errors': ['No articles found on page']
            }
        
        articles_added = 0
        articles_skipped = 0
        errors = []
        
        # Limit number of articles to scrape per run
        article_urls = article_urls[:20]  # Limit to 20 articles per scrape
        
        for url in article_urls:
            try:
                # Check for duplicates
                if Article.objects.filter(source_url=url).exists():
                    articles_skipped += 1
                    continue
                
                # Scrape article page
                article_data = self.html_scraper.scrape_article(url)
                
                if not article_data.get('success'):
                    errors.append(f"Failed to scrape {url}")
                    articles_skipped += 1
                    continue
                
                # Create article
                Article.objects.create(
                    title=article_data.get('title', ''),
                    summary=article_data.get('summary', ''),
                    full_text=article_data.get('full_text', ''),
                    source_url=url,
                    image_url=article_data.get('image_url'),
                    published_at=article_data.get('published_at'),
                    source=source,
                )
                articles_added += 1
                
            except Exception as e:
                logger.error(f"Error scraping article {url}: {str(e)}")
                articles_skipped += 1
                errors.append(f"Error scraping {url}: {str(e)}")
                continue
        
        return {
            'articles_found': len(article_urls),
            'articles_added': articles_added,
            'articles_skipped': articles_skipped,
            'errors': errors
        }


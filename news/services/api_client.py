"""
API Client Service for news APIs
"""
import requests
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class APIClient:
    """Service for fetching news from APIs."""

    def __init__(self, timeout=30):
        self.timeout = timeout
        self.session = requests.Session()

    def fetch_news(self, api_url: str, api_key: str = None, params: Dict = None) -> Dict:
        """
        Fetch news from an API endpoint.
        
        Args:
            api_url: API endpoint URL
            api_key: Optional API key
            params: Additional query parameters
            
        Returns:
            Dict with 'articles' list and 'success' status
        """
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            if api_key:
                # Common API key patterns
                if 'api_key' in api_url.lower() or 'key=' in api_url.lower():
                    # Key in URL
                    pass
                else:
                    headers['X-API-Key'] = api_key
                    headers['Authorization'] = f'Bearer {api_key}'
            
            request_params = params or {}
            if api_key and 'api_key' not in request_params and 'key' not in request_params:
                request_params['api_key'] = api_key
            
            response = self.session.get(api_url, headers=headers, params=request_params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            
            # Parse different API response formats
            articles = self._parse_api_response(data)
            
            return {
                'articles': articles,
                'success': True
            }
            
        except requests.RequestException as e:
            logger.error(f"Error fetching API {api_url}: {str(e)}")
            return {
                'articles': [],
                'success': False,
                'error': str(e)
            }
        except Exception as e:
            logger.error(f"Error parsing API response {api_url}: {str(e)}")
            return {
                'articles': [],
                'success': False,
                'error': str(e)
            }

    def _parse_api_response(self, data: Dict) -> List[Dict]:
        """Parse API response into standardized article format."""
        articles = []
        
        # Try different common API response formats
        items = None
        
        if isinstance(data, list):
            items = data
        elif 'articles' in data:
            items = data['articles']
        elif 'results' in data:
            items = data['results']
        elif 'data' in data:
            items = data['data']
        elif 'items' in data:
            items = data['items']
        
        if not items:
            return articles
        
        for item in items:
            article = self._parse_article_item(item)
            if article:
                articles.append(article)
        
        return articles

    def _parse_article_item(self, item: Dict) -> Optional[Dict]:
        """Parse a single article item from API response."""
        try:
            # Extract title
            title = item.get('title') or item.get('headline') or item.get('name') or ''
            if not title:
                return None
            
            # Extract URL
            url = item.get('url') or item.get('link') or item.get('webUrl') or item.get('web_url') or ''
            if not url:
                return None
            
            # Extract summary/description
            summary = item.get('description') or item.get('summary') or item.get('excerpt') or item.get('snippet') or ''
            
            # Extract full text
            full_text = item.get('content') or item.get('text') or item.get('body') or summary
            
            # Extract image
            image_url = None
            if 'urlToImage' in item:
                image_url = item['urlToImage']
            elif 'image' in item:
                if isinstance(item['image'], str):
                    image_url = item['image']
                elif isinstance(item['image'], dict):
                    image_url = item['image'].get('url') or item['image'].get('src')
            elif 'media' in item and item['media']:
                if isinstance(item['media'], list) and len(item['media']) > 0:
                    image_url = item['media'][0].get('url') or item['media'][0].get('src')
            
            # Extract published date
            from datetime import datetime
            from dateutil import parser
            from django.utils import timezone
            
            published_at = timezone.now()
            date_fields = ['publishedAt', 'published_at', 'published', 'pubDate', 'date', 'created_at']
            for field in date_fields:
                if field in item and item[field]:
                    try:
                        dt = parser.parse(str(item[field]))
                        # Make timezone-aware if naive
                        if timezone.is_naive(dt):
                            dt = timezone.make_aware(dt)
                        published_at = dt
                        break
                    except:
                        pass
            
            return {
                'title': title.strip(),
                'summary': summary[:1000] if summary else '',
                'full_text': full_text[:5000] if full_text else '',
                'source_url': url.strip(),
                'image_url': image_url,
                'published_at': published_at,
            }
            
        except Exception as e:
            logger.error(f"Error parsing article item: {str(e)}")
            return None


"""
RSS Feed Parser Service
"""
import feedparser
import requests
from datetime import datetime
from django.utils import timezone
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class RSSParser:
    """Service for parsing RSS feeds."""

    def __init__(self, timeout=30):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })

    def parse_feed(self, rss_url: str) -> Dict:
        """
        Parse RSS feed and return structured data.
        
        Args:
            rss_url: URL of the RSS feed
            
        Returns:
            Dict with 'entries' list and 'feed_info' dict
        """
        try:
            response = self.session.get(rss_url, timeout=self.timeout)
            response.raise_for_status()
            
            feed = feedparser.parse(response.content)
            
            if feed.bozo and feed.bozo_exception:
                logger.warning(f"RSS feed parsing warning for {rss_url}: {feed.bozo_exception}")
            
            entries = []
            for entry in feed.entries:
                parsed_entry = self._parse_entry(entry)
                if parsed_entry:
                    entries.append(parsed_entry)
            
            feed_info = {
                'title': feed.feed.get('title', ''),
                'description': feed.feed.get('description', ''),
                'link': feed.feed.get('link', ''),
            }
            
            return {
                'entries': entries,
                'feed_info': feed_info,
                'success': True
            }
            
        except requests.RequestException as e:
            logger.error(f"Error fetching RSS feed {rss_url}: {str(e)}")
            return {
                'entries': [],
                'feed_info': {},
                'success': False,
                'error': str(e)
            }
        except Exception as e:
            logger.error(f"Error parsing RSS feed {rss_url}: {str(e)}")
            return {
                'entries': [],
                'feed_info': {},
                'success': False,
                'error': str(e)
            }

    def _parse_entry(self, entry) -> Optional[Dict]:
        """Parse a single RSS entry."""
        try:
            # Extract title
            title = entry.get('title', '').strip()
            if not title:
                return None

            # Extract link
            link = entry.get('link', '').strip()
            if not link:
                return None

            # Extract summary/description
            summary = ''
            if 'summary' in entry:
                summary = entry.summary
            elif 'description' in entry:
                summary = entry.description
            
            # Clean HTML from summary
            summary = self._clean_html(summary)

            # Extract published date
            published_at = None
            if 'published_parsed' in entry and entry.published_parsed:
                published_at = timezone.make_aware(datetime(*entry.published_parsed[:6]))
            elif 'updated_parsed' in entry and entry.updated_parsed:
                published_at = timezone.make_aware(datetime(*entry.updated_parsed[:6]))
            else:
                published_at = timezone.now()

            # Extract image
            image_url = None
            if 'media_content' in entry and entry.media_content:
                image_url = entry.media_content[0].get('url', '')
            elif 'links' in entry:
                for link_obj in entry.links:
                    if link_obj.get('type', '').startswith('image/'):
                        image_url = link_obj.get('href', '')
                        break
            
            # Try to extract image from summary HTML
            if not image_url:
                image_url = self._extract_image_from_html(summary)

            return {
                'title': title,
                'summary': summary[:1000] if summary else '',  # Limit summary length
                'source_url': link,
                'published_at': published_at,
                'image_url': image_url,
            }
            
        except Exception as e:
            logger.error(f"Error parsing RSS entry: {str(e)}")
            return None

    def _clean_html(self, html_text: str) -> str:
        """Remove HTML tags from text."""
        if not html_text:
            return ''
        
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html_text, 'html.parser')
            return soup.get_text(separator=' ', strip=True)
        except:
            # Fallback: simple regex-based cleaning
            import re
            return re.sub(r'<[^>]+>', '', html_text)

    def _extract_image_from_html(self, html_text: str) -> Optional[str]:
        """Extract first image URL from HTML."""
        if not html_text:
            return None
        
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html_text, 'html.parser')
            img_tag = soup.find('img')
            if img_tag and img_tag.get('src'):
                return img_tag['src']
        except:
            pass
        
        return None


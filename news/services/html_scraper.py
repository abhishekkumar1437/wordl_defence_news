"""
HTML Scraper Service for news websites
"""
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from typing import Dict, List, Optional
import logging
import re

logger = logging.getLogger(__name__)


class HTMLScraper:
    """Service for scraping HTML news pages."""

    def __init__(self, timeout=30):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })

    def scrape_article(self, url: str) -> Dict:
        """
        Scrape a single article page.
        
        Args:
            url: URL of the article page
            
        Returns:
            Dict with article data
        """
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            article_data = {
                'title': self._extract_title(soup),
                'summary': self._extract_summary(soup),
                'full_text': self._extract_full_text(soup),
                'image_url': self._extract_image(soup, url),
                'published_at': self._extract_published_date(soup),
                'success': True
            }
            
            return article_data
            
        except requests.RequestException as e:
            logger.error(f"Error fetching URL {url}: {str(e)}")
            return {'success': False, 'error': str(e)}
        except Exception as e:
            logger.error(f"Error scraping URL {url}: {str(e)}")
            return {'success': False, 'error': str(e)}

    def scrape_list_page(self, url: str, article_selector: str = None) -> List[Dict]:
        """
        Scrape a list page to extract article links.
        
        Args:
            url: URL of the list page
            article_selector: CSS selector for article links
            
        Returns:
            List of article URLs
        """
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            article_urls = []
            
            # Try common article link patterns
            if article_selector:
                links = soup.select(article_selector)
            else:
                # Default: look for common patterns
                links = soup.find_all('a', href=True)
            
            base_url = '/'.join(url.split('/')[:3])
            
            for link in links:
                href = link.get('href', '')
                if not href:
                    continue
                
                # Make absolute URL
                if href.startswith('/'):
                    href = base_url + href
                elif not href.startswith('http'):
                    continue
                
                # Filter out non-article links
                if self._is_article_url(href):
                    article_urls.append(href)
            
            return list(set(article_urls))  # Remove duplicates
            
        except Exception as e:
            logger.error(f"Error scraping list page {url}: {str(e)}")
            return []

    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract article title."""
        # Try Open Graph title
        og_title = soup.find('meta', property='og:title')
        if og_title and og_title.get('content'):
            return og_title['content'].strip()
        
        # Try meta title
        title_tag = soup.find('meta', {'name': 'title'})
        if title_tag and title_tag.get('content'):
            return title_tag['content'].strip()
        
        # Try h1
        h1 = soup.find('h1')
        if h1:
            return h1.get_text(strip=True)
        
        # Try title tag
        title_tag = soup.find('title')
        if title_tag:
            return title_tag.get_text(strip=True)
        
        return ''

    def _extract_summary(self, soup: BeautifulSoup) -> str:
        """Extract article summary/description."""
        # Try Open Graph description
        og_desc = soup.find('meta', property='og:description')
        if og_desc and og_desc.get('content'):
            return og_desc['content'].strip()
        
        # Try meta description
        meta_desc = soup.find('meta', {'name': 'description'})
        if meta_desc and meta_desc.get('content'):
            return meta_desc['content'].strip()
        
        # Try common summary classes
        for selector in ['.summary', '.excerpt', '.lead', '[class*="summary"]', '[class*="excerpt"]']:
            elem = soup.select_one(selector)
            if elem:
                text = elem.get_text(strip=True)
                if text:
                    return text[:500]  # Limit length
        
        return ''

    def _extract_full_text(self, soup: BeautifulSoup) -> str:
        """Extract full article text."""
        # Try common article content selectors
        selectors = [
            'article',
            '[role="article"]',
            '.article-content',
            '.post-content',
            '.entry-content',
            '[class*="article"]',
            '[class*="content"]',
            'main',
        ]
        
        for selector in selectors:
            content = soup.select_one(selector)
            if content:
                text = content.get_text(separator='\n', strip=True)
                if len(text) > 200:  # Ensure substantial content
                    return text
        
        # Fallback: get all paragraph text
        paragraphs = soup.find_all('p')
        text = '\n'.join([p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)])
        return text[:5000]  # Limit length

    def _extract_image(self, soup: BeautifulSoup, base_url: str) -> Optional[str]:
        """Extract article image."""
        # Try Open Graph image
        og_image = soup.find('meta', property='og:image')
        if og_image and og_image.get('content'):
            img_url = og_image['content']
            if not img_url.startswith('http'):
                base = '/'.join(base_url.split('/')[:3])
                img_url = base + img_url if img_url.startswith('/') else base + '/' + img_url
            return img_url
        
        # Try first image in article
        article = soup.find('article') or soup.find('main') or soup
        img = article.find('img') if article else None
        if img and img.get('src'):
            img_url = img['src']
            if not img_url.startswith('http'):
                base = '/'.join(base_url.split('/')[:3])
                img_url = base + img_url if img_url.startswith('/') else base + '/' + img_url
            return img_url
        
        return None

    def _extract_published_date(self, soup: BeautifulSoup) -> datetime:
        """Extract published date."""
        from django.utils import timezone
        
        # Try meta tags
        for prop in ['article:published_time', 'og:published_time', 'datePublished']:
            meta = soup.find('meta', property=prop) or soup.find('meta', {'name': prop})
            if meta and meta.get('content'):
                try:
                    from dateutil import parser
                    dt = parser.parse(meta['content'])
                    # Make timezone-aware if naive
                    if timezone.is_naive(dt):
                        dt = timezone.make_aware(dt)
                    return dt
                except:
                    pass
        
        # Try time tag
        time_tag = soup.find('time')
        if time_tag:
            datetime_attr = time_tag.get('datetime') or time_tag.get('pubdate')
            if datetime_attr:
                try:
                    from dateutil import parser
                    dt = parser.parse(datetime_attr)
                    # Make timezone-aware if naive
                    if timezone.is_naive(dt):
                        dt = timezone.make_aware(dt)
                    return dt
                except:
                    pass
        
        return timezone.now()

    def _is_article_url(self, url: str) -> bool:
        """Check if URL looks like an article URL."""
        # Filter out common non-article patterns
        exclude_patterns = [
            r'/tag/',
            r'/category/',
            r'/author/',
            r'/page/',
            r'/search',
            r'/login',
            r'/register',
            r'\.(jpg|jpeg|png|gif|pdf|zip)$',
            r'#',
        ]
        
        for pattern in exclude_patterns:
            if re.search(pattern, url, re.IGNORECASE):
                return False
        
        # Should have some path segments
        if url.count('/') < 3:
            return False
        
        return True


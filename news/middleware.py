"""
Middleware for tracking site visits.
"""
import logging
from django.utils import timezone
from django.utils.deprecation import MiddlewareMixin
from .models import SiteVisit

logger = logging.getLogger(__name__)

# Common bot user agents
BOT_USER_AGENTS = [
    'bot', 'crawler', 'spider', 'scraper', 'facebookexternalhit',
    'twitterbot', 'linkedinbot', 'googlebot', 'bingbot', 'slurp',
    'duckduckbot', 'baiduspider', 'yandexbot', 'sogou', 'exabot',
    'ia_archiver', 'msnbot', 'ahrefsbot', 'semrushbot', 'mj12bot'
]


class VisitTrackingMiddleware(MiddlewareMixin):
    """
    Middleware to track site visits for analytics.
    """
    def process_request(self, request):
        # Skip tracking for admin, API, and static files
        if (request.path.startswith('/admin/') or 
            request.path.startswith('/api/') or 
            request.path.startswith('/static/') or
            request.path.startswith('/media/') or
            request.path.startswith('/favicon.ico') or
            request.path.startswith('/robots.txt')):
            return None
        
        # Get client IP
        ip_address = self.get_client_ip(request)
        
        # Get user agent
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        
        # Check if it's a bot
        is_bot = any(bot in user_agent.lower() for bot in BOT_USER_AGENTS)
        
        # Skip tracking bots (optional - you can change this)
        if is_bot:
            return None
        
        # Get referer
        referer = request.META.get('HTTP_REFERER', '')
        
        # Get session ID
        session_id = request.session.session_key or ''
        
        # Get location info (simplified - in production, use GeoIP2 or similar)
        # Try to get from IP geolocation service if not localhost
        country, region, city = self.get_location_info(ip_address)
        
        # If location is empty and not localhost, try to get from IP geolocation service
        if not country and ip_address not in ['127.0.0.1', '::1', 'localhost']:
            try:
                import requests
                # Using ip-api.com (free, no API key needed, 45 requests/minute limit)
                response = requests.get(f'http://ip-api.com/json/{ip_address}?fields=status,country,regionName,city', timeout=2)
                if response.status_code == 200:
                    data = response.json()
                    if data.get('status') == 'success':
                        country = data.get('country', '')
                        region = data.get('regionName', '')
                        city = data.get('city', '')
            except Exception:
                # If service fails, continue with empty location
                pass
        
        # Create visit record (async would be better, but this works)
        try:
            SiteVisit.objects.create(
                ip_address=ip_address,
                user_agent=user_agent[:500] if len(user_agent) > 500 else user_agent,
                referer=referer[:500] if referer else None,
                path=request.path[:500],
                country=country,
                region=region,
                city=city,
                is_bot=is_bot,
                session_id=session_id,
                visited_at=timezone.now()
            )
        except Exception as e:
            # Log but don't break the request
            logger.error(f"Error tracking visit: {str(e)}")
        
        return None
    
    def get_client_ip(self, request):
        """Get client IP address from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR', '127.0.0.1')
        return ip
    
    def get_location_info(self, ip_address):
        """
        Get location info from IP address.
        Returns empty strings by default. Location is fetched via API in process_request if needed.
        """
        return '', '', ''


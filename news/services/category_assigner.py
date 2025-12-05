"""
Category Assignment Service - Automatically assigns categories to articles
"""
from typing import Optional
import logging
from ..models import Article, Category

logger = logging.getLogger(__name__)


class CategoryAssigner:
    """Service for automatically assigning categories to articles based on keywords."""
    
    # Category keywords mapping
    CATEGORY_KEYWORDS = {
        'Military': ['military', 'defense', 'defence', 'armed forces', 'soldier', 'troop', 'combat', 'warfare'],
        'Navy': ['navy', 'naval', 'ship', 'submarine', 'destroyer', 'frigate', 'carrier', 'maritime', 'sea', 'ocean'],
        'Air Force': ['air force', 'airforce', 'aircraft', 'fighter', 'bomber', 'drone', 'uav', 'aviation', 'aerial', 'aircraft carrier'],
        'Army': ['army', 'infantry', 'tank', 'artillery', 'ground forces', 'soldier', 'brigade', 'division'],
        'Cyber': ['cyber', 'cybersecurity', 'hacking', 'malware', 'ransomware', 'digital', 'network security', 'information warfare'],
        'Space': ['space', 'satellite', 'missile defense', 'orbital', 'space force', 'nasa', 'rocket', 'launch'],
        'Geopolitics': ['geopolitics', 'diplomacy', 'international relations', 'treaty', 'alliance', 'sanctions', 'trade war'],
        'Technology': ['technology', 'innovation', 'ai', 'artificial intelligence', 'robotics', 'autonomous', 'sensor', 'radar'],
        'Intelligence': ['intelligence', 'spy', 'espionage', 'cia', 'fbi', 'nsa', 'surveillance', 'reconnaissance'],
        'Defence Industry': ['defense industry', 'defence industry', 'contract', 'procurement', 'manufacturing', 'lockheed', 'boeing', 'raytheon'],
    }
    
    def assign_category(self, article: Article) -> Optional[Category]:
        """
        Assign a category to an article based on title and summary content.
        
        Args:
            article: Article instance to categorize
            
        Returns:
            Category instance or None if no match found
        """
        if article.category:
            # Already has a category
            return article.category
        
        # Combine title and summary for analysis
        text_to_analyze = f"{article.title} {article.summary}".lower()
        
        # Score each category
        category_scores = {}
        for category_name, keywords in self.CATEGORY_KEYWORDS.items():
            score = 0
            for keyword in keywords:
                if keyword.lower() in text_to_analyze:
                    # Longer keywords get higher scores
                    score += len(keyword)
            
            if score > 0:
                category_scores[category_name] = score
        
        if not category_scores:
            return None
        
        # Get category with highest score
        best_category_name = max(category_scores, key=category_scores.get)
        
        try:
            category = Category.objects.get(name=best_category_name)
            return category
        except Category.DoesNotExist:
            logger.warning(f"Category '{best_category_name}' not found in database")
            return None
    
    def assign_category_to_article(self, article: Article) -> bool:
        """
        Assign category to an article and save it.
        
        Returns:
            True if category was assigned, False otherwise
        """
        category = self.assign_category(article)
        if category:
            article.category = category
            article.save(update_fields=['category'])
            return True
        return False
    
    def categorize_all_uncategorized(self) -> dict:
        """
        Categorize all articles that don't have a category.
        
        Returns:
            Dict with counts of categorized articles
        """
        uncategorized = Article.objects.filter(category__isnull=True)
        total = uncategorized.count()
        categorized = 0
        
        for article in uncategorized:
            if self.assign_category_to_article(article):
                categorized += 1
        
        return {
            'total_uncategorized': total,
            'categorized': categorized,
            'remaining': total - categorized
        }


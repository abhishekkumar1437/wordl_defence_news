"""
Management command for daily scraping of all news sources
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from news.models import NewsSource
from news.services.news_ingestion import NewsIngestionService
from news.services.category_assigner import CategoryAssigner


class Command(BaseCommand):
    help = 'Scrape all active news sources and categorize articles (for daily use)'

    def handle(self, *args, **options):
        service = NewsIngestionService()
        category_assigner = CategoryAssigner()
        
        sources = NewsSource.objects.filter(is_active=True).order_by('-priority')
        
        if not sources.exists():
            self.stdout.write(self.style.WARNING('No active news sources found. Add sources in admin panel first.'))
            return
        
        self.stdout.write(self.style.SUCCESS(f'Starting daily scrape for {sources.count()} active source(s)...\n'))
        
        total_added = 0
        total_found = 0
        
        # Scrape all sources
        for source in sources:
            self.stdout.write(f'Scraping {source.name} ({source.source_type})...')
            try:
                result = service.ingest_from_source(source)
                articles_found = result.get('articles_found', 0)
                articles_added = result.get('articles_added', 0)
                articles_skipped = result.get('articles_skipped', 0)
                
                total_found += articles_found
                total_added += articles_added
                
                if articles_added > 0:
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'  ✓ Found {articles_found} articles, added {articles_added} new, skipped {articles_skipped} duplicates'
                        )
                    )
                elif articles_found > 0:
                    self.stdout.write(
                        self.style.WARNING(
                            f'  - Found {articles_found} articles, but all were duplicates (skipped {articles_skipped})'
                        )
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING(
                            f'  - No articles found or error occurred'
                        )
                    )
                    
                if result.get('errors'):
                    for error in result['errors'][:3]:  # Show first 3 errors
                        self.stdout.write(self.style.ERROR(f'    Error: {error}'))
                        
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'  ✗ Error: {str(e)}'))
            
            self.stdout.write('')
        
        # Categorize any uncategorized articles
        self.stdout.write('Categorizing uncategorized articles...')
        categorization_result = category_assigner.categorize_all_uncategorized()
        
        if categorization_result['categorized'] > 0:
            self.stdout.write(
                self.style.SUCCESS(
                    f'  ✓ Categorized {categorization_result["categorized"]} articles'
                )
            )
        
        self.stdout.write(self.style.SUCCESS(f'\nDaily scraping complete!'))
        self.stdout.write(f'Total articles found: {total_found}')
        self.stdout.write(self.style.SUCCESS(f'Total articles added: {total_added}'))
        if categorization_result['categorized'] > 0:
            self.stdout.write(self.style.SUCCESS(f'Articles categorized: {categorization_result["categorized"]}'))


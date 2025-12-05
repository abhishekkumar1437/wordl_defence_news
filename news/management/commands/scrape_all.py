"""
Management command to scrape all active news sources
"""
from django.core.management.base import BaseCommand
from news.models import NewsSource
from news.services.news_ingestion import NewsIngestionService


class Command(BaseCommand):
    help = 'Scrape all active news sources'

    def handle(self, *args, **options):
        service = NewsIngestionService()
        sources = NewsSource.objects.filter(is_active=True).order_by('-priority')
        
        if not sources.exists():
            self.stdout.write(self.style.WARNING('No active news sources found. Add sources in admin panel first.'))
            return
        
        self.stdout.write(self.style.SUCCESS(f'Found {sources.count()} active source(s) to scrape...\n'))
        
        total_added = 0
        total_found = 0
        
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
        
        self.stdout.write(self.style.SUCCESS(f'\nScraping complete!'))
        self.stdout.write(f'Total articles found: {total_found}')
        self.stdout.write(self.style.SUCCESS(f'Total articles added: {total_added}'))


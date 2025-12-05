"""
Management command to initialize default categories and sample news sources
"""
from django.core.management.base import BaseCommand
from news.models import Category, NewsSource


class Command(BaseCommand):
    help = 'Initialize default categories and sample news sources'

    def handle(self, *args, **options):
        # Create categories
        categories_data = [
            {'name': 'Military', 'description': 'General military news and updates'},
            {'name': 'Geopolitics', 'description': 'Geopolitical developments and international relations'},
            {'name': 'Navy', 'description': 'Naval forces and maritime defence news'},
            {'name': 'Air Force', 'description': 'Air force and aviation defence news'},
            {'name': 'Army', 'description': 'Army and ground forces news'},
            {'name': 'Cyber', 'description': 'Cybersecurity and cyber defence news'},
            {'name': 'Space', 'description': 'Space defence and satellite news'},
            {'name': 'Technology', 'description': 'Defence technology and innovation'},
            {'name': 'Intelligence', 'description': 'Intelligence and security news'},
            {'name': 'Defence Industry', 'description': 'Defence industry and procurement news'},
        ]

        for cat_data in categories_data:
            category, created = Category.objects.get_or_create(
                name=cat_data['name'],
                defaults={'description': cat_data['description']}
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created category: {category.name}'))
            else:
                self.stdout.write(self.style.WARNING(f'Category already exists: {category.name}'))

        # Create sample news sources (RSS feeds)
        sources_data = [
            {
                'name': 'Defense News',
                'source_type': 'rss',
                'rss_url': 'https://www.defensenews.com/arc/outboundfeeds/rss/',
                'website_url': 'https://www.defensenews.com/',
                'country': 'USA',
                'priority': 10,
            },
            {
                'name': 'Jane\'s Defence Weekly',
                'source_type': 'rss',
                'rss_url': 'https://www.janes.com/rss',
                'website_url': 'https://www.janes.com/',
                'country': 'UK',
                'priority': 9,
            },
            {
                'name': 'Naval News',
                'source_type': 'rss',
                'rss_url': 'https://www.navalnews.com/feed/',
                'website_url': 'https://www.navalnews.com/',
                'country': 'International',
                'priority': 8,
            },
            {
                'name': 'Air Force Magazine',
                'source_type': 'rss',
                'rss_url': 'https://www.airforcemag.com/feed/',
                'website_url': 'https://www.airforcemag.com/',
                'country': 'USA',
                'priority': 8,
            },
            {
                'name': 'The War Zone',
                'source_type': 'rss',
                'rss_url': 'https://www.thedrive.com/the-war-zone/rss',
                'website_url': 'https://www.thedrive.com/the-war-zone',
                'country': 'USA',
                'priority': 7,
            },
            {
                'name': 'Defence Blog',
                'source_type': 'rss',
                'rss_url': 'https://defence-blog.com/feed/',
                'website_url': 'https://defence-blog.com/',
                'country': 'International',
                'priority': 7,
            },
            {
                'name': 'Breaking Defense',
                'source_type': 'rss',
                'rss_url': 'https://breakingdefense.com/feed/',
                'website_url': 'https://breakingdefense.com/',
                'country': 'USA',
                'priority': 8,
            },
            {
                'name': 'Defence Connect',
                'source_type': 'rss',
                'rss_url': 'https://www.defenceconnect.com.au/rss',
                'website_url': 'https://www.defenceconnect.com.au/',
                'country': 'Australia',
                'priority': 6,
            },
        ]

        for source_data in sources_data:
            source, created = NewsSource.objects.get_or_create(
                name=source_data['name'],
                defaults=source_data
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created source: {source.name}'))
            else:
                self.stdout.write(self.style.WARNING(f'Source already exists: {source.name}'))

        self.stdout.write(self.style.SUCCESS('\nInitialization complete!'))


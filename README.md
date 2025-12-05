# World Defence News Aggregator

A production-ready Django-based news aggregator that collects defence news from multiple global sources using RSS feeds, APIs, and HTML scraping.

## Features

- **Multi-source News Collection**: RSS feeds, API endpoints, and HTML scraping
- **Automatic Deduplication**: Prevents duplicate articles
- **SEO Optimized**: Meta tags, Open Graph, JSON-LD schema, sitemaps
- **Mobile Responsive**: Clean, modern UI with TailwindCSS
- **RESTful API**: DRF endpoints for articles, categories, and sources
- **Scheduled Scraping**: Celery beat for automated news collection
- **Admin Panel**: Extended Django admin with scraping controls
- **Category & Country Filtering**: Organize news by category and country

## Tech Stack

- Python 3.10+
- Django 5+
- PostgreSQL (SQLite for development)
- Celery + Redis
- Django REST Framework
- TailwindCSS
- BeautifulSoup4 + feedparser + requests

## Installation

### Prerequisites

- Python 3.10 or higher
- PostgreSQL (optional, SQLite works for development)
- Redis (for Celery)

### Setup

1. **Clone the repository**
```bash
git clone <repository-url>
cd wordl_defence_news
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment variables**

Create a `.env` file:
```env
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
DB_NAME=defence_news
DB_USER=your_db_user
DB_PASSWORD=your_db_password
DB_HOST=localhost
DB_PORT=5432
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

5. **Run migrations**
```bash
python manage.py migrate
```

6. **Create superuser**
```bash
python manage.py createsuperuser
```

7. **Initialize default data**
```bash
python manage.py init_data
```

8. **Collect static files**
```bash
python manage.py collectstatic
```

## Running the Application

### Development

1. **Start Django development server**
```bash
python manage.py runserver
```

2. **Start Redis** (in a separate terminal)
   - **Linux/Mac**: `redis-server`
   - **Windows**: See `WINDOWS_SETUP.md` for Redis installation options
   - **Alternative**: Skip Redis and use manual scraping from admin (see below)

3. **Start Celery worker** (in a separate terminal, optional)
```bash
celery -A defence_news worker --loglevel=info
```

4. **Start Celery beat** (in a separate terminal, optional)
```bash
celery -A defence_news beat --loglevel=info
```

**Note for Windows Users**: Redis installation on Windows requires additional setup. See `WINDOWS_SETUP.md` for detailed instructions. You can run the project **without Redis/Celery** and use manual scraping from the admin panel instead.

### Production with Docker

1. **Build and start containers**
```bash
docker-compose up -d
```

2. **Run migrations**
```bash
docker-compose exec web python manage.py migrate
```

3. **Create superuser**
```bash
docker-compose exec web python manage.py createsuperuser
```

4. **Initialize data**
```bash
docker-compose exec web python manage.py init_data
```

## Project Structure

```
wordl_defence_news/
├── defence_news/          # Django project settings
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── celery.py
├── news/                  # Main news app
│   ├── models.py          # Article, Category, NewsSource, ScrapeLog
│   ├── views.py           # Frontend views
│   ├── api_views.py       # DRF API views
│   ├── tasks.py           # Celery tasks
│   ├── admin.py           # Admin configuration
│   ├── services/          # Business logic
│   │   ├── rss_parser.py
│   │   ├── api_client.py
│   │   ├── html_scraper.py
│   │   └── news_ingestion.py
│   └── management/
│       └── commands/
│           └── init_data.py
├── templates/             # Django templates
│   ├── base.html
│   └── news/
├── static/                # Static files
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Usage

### Adding News Sources

1. **Via Admin Panel** (recommended)
   - Go to `/admin/news/newssource/add/`
   - Fill in source details (name, RSS URL, type, etc.)
   - Set `is_active=True` to enable scraping

2. **Via Management Command**
   - Edit `news/management/commands/init_data.py`
   - Add your source to the `sources_data` list
   - Run `python manage.py init_data`

### Manual Scraping (No Redis/Celery Required!)

**Web scraping works perfectly on Windows without WSL or Redis!** All scraping services (RSS, API, HTML) work natively.

**Via Admin Panel:**
1. Go to `/admin/news/newssource/`
2. Select one or more news sources
3. Choose action: "Trigger RSS scraping", "Trigger API scraping", or "Trigger scraper"
4. Click "Go" - scraping happens immediately!

**Via Django Shell:**
```python
from news.models import NewsSource
from news.services.news_ingestion import NewsIngestionService

source = NewsSource.objects.get(name="Defense News")
service = NewsIngestionService()
result = service.ingest_from_source(source)
print(f"Added {result['articles_added']} articles")
```

**See `SCRAPING_GUIDE.md` for detailed scraping examples.**

### API Endpoints

- `GET /api/articles/` - List all articles
- `GET /api/articles/{id}/` - Article detail
- `GET /api/articles/featured/` - Featured articles
- `GET /api/articles/latest/?limit=20` - Latest articles
- `GET /api/articles/by_country/?country=USA` - Articles by country
- `GET /api/categories/` - List categories
- `GET /api/categories/{slug}/articles/` - Articles in category
- `GET /api/sources/` - List sources
- `GET /api/sources/{slug}/articles/` - Articles from source

## Deployment

### Ubuntu + Nginx + Gunicorn

1. **Install dependencies**
```bash
sudo apt update
sudo apt install python3-pip python3-venv postgresql nginx redis-server
```

2. **Setup PostgreSQL**
```bash
sudo -u postgres createdb defence_news
sudo -u postgres createuser defence_news_user
```

3. **Clone and setup project**
```bash
cd /var/www
sudo git clone <repository-url> defence_news
cd defence_news
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

4. **Configure environment**
```bash
sudo nano .env
# Add production settings
```

5. **Run migrations**
```bash
python manage.py migrate
python manage.py collectstatic
```

6. **Setup Gunicorn**
```bash
sudo cp gunicorn_config.py /etc/gunicorn.d/defence_news.py
sudo systemctl start gunicorn
sudo systemctl enable gunicorn
```

7. **Configure Nginx**
```bash
sudo cp nginx.conf /etc/nginx/sites-available/defence_news
sudo ln -s /etc/nginx/sites-available/defence_news /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

8. **Setup Celery services**
```bash
sudo nano /etc/systemd/system/celery.service
sudo nano /etc/systemd/system/celery-beat.service
sudo systemctl daemon-reload
sudo systemctl start celery celery-beat
sudo systemctl enable celery celery-beat
```

9. **SSL Certificate** (Let's Encrypt)
```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

## Scraping Schedule

- **RSS Feeds**: Every 30 minutes
- **API Sources**: Every 1 hour
- **HTML Scrapers**: Every 2 hours

Configure in `defence_news/settings.py` under `CELERY_BEAT_SCHEDULE`.

## SEO Features

- Meta titles and descriptions
- Open Graph tags
- Twitter Card tags
- JSON-LD structured data
- XML sitemap (`/sitemap.xml`)
- Robots.txt (`/robots.txt`)
- SEO-friendly URLs (slugs)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

MIT License

## Support

For issues and questions, please open an issue on GitHub.


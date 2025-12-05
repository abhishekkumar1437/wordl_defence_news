# How to Collect News Every Day

This guide explains all methods to automatically collect news daily from all your sources.

## 📋 Quick Summary

You have **3 options** for daily news collection:

1. **Manual Command** (Easiest - No setup needed)
2. **Windows Task Scheduler** (Automatic - No Redis needed)
3. **Celery Beat** (Automatic - Requires Redis)

---

## Method 1: Manual Daily Scraping (Easiest)

### Run Once Per Day

Simply run this command every day:

```bash
python manage.py scrape_daily
```

**What it does:**
- ✅ Scrapes all active news sources (RSS, API, HTML)
- ✅ Automatically categorizes new articles
- ✅ Categorizes any uncategorized existing articles
- ✅ Shows detailed progress and results

**Example Output:**
```
Starting daily scrape for 8 active source(s)...

Scraping Defense News (rss)...
  ✓ Found 25 articles, added 5 new, skipped 20 duplicates

Scraping Naval News (rss)...
  ✓ Found 10 articles, added 3 new, skipped 7 duplicates

Categorizing uncategorized articles...
  ✓ Categorized 82 articles

Daily scraping complete!
Total articles found: 90
Total articles added: 8
Articles categorized: 82
```

**Best for:** Testing, manual control, or when you don't need full automation.

---

## Method 2: Windows Task Scheduler (Automatic - Recommended for Windows)

### Setup Automatic Daily Scraping Without Redis

This method works on Windows without needing Redis or Celery.

#### Step 1: Create Batch File

Create a file `daily_scrape.bat` in your project root:

```batch
@echo off
cd C:\Users\a387kuma\Documents\wordl_defence_news
call venv\Scripts\activate.bat
python manage.py scrape_daily
```

**Important:** Update the path to match your project location!

#### Step 2: Schedule in Windows Task Scheduler

1. **Open Task Scheduler:**
   - Press `Win + R`
   - Type `taskschd.msc` and press Enter

2. **Create Basic Task:**
   - Click "Create Basic Task" in the right panel
   - Name: "Daily News Scraping"
   - Description: "Scrape all news sources daily"

3. **Set Trigger:**
   - Choose "Daily"
   - Set time (e.g., 6:00 AM)
   - Choose "Recur every: 1 days"

4. **Set Action:**
   - Choose "Start a program"
   - Program/script: Browse to your `daily_scrape.bat` file
   - Start in: `C:\Users\a387kuma\Documents\wordl_defence_news`

5. **Finish:**
   - Review settings
   - Check "Open the Properties dialog..."
   - Click Finish

6. **Configure Properties:**
   - General tab: Check "Run whether user is logged on or not"
   - Conditions tab: Uncheck "Start the task only if the computer is on AC power"
   - Settings tab: 
     - Check "Allow task to be run on demand"
     - Check "Run task as soon as possible after a scheduled start is missed"
     - Set "If the task fails, restart every: 10 minutes"

7. **Test:**
   - Right-click the task → "Run"
   - Check if it works correctly

**Best for:** Windows users who want automation without Redis/Celery setup.

---

## Method 3: Celery Beat (Automatic - Requires Redis)

### Setup Automatic Daily Scraping with Celery

This method provides the most robust automation but requires Redis.

#### Prerequisites

1. **Install Redis** (see `WINDOWS_SETUP.md` for Windows instructions)
2. **Start Redis:**
   ```bash
   redis-server
   ```

#### Step 1: Start Celery Worker

Open a terminal and run:

```bash
celery -A defence_news worker --loglevel=info
```

Keep this running in the background.

#### Step 2: Start Celery Beat (Scheduler)

Open another terminal and run:

```bash
celery -A defence_news beat --loglevel=info
```

Keep this running - it will trigger tasks automatically.

#### Step 3: Verify Schedule

The daily scraping is already configured in `defence_news/settings.py`:

```python
CELERY_BEAT_SCHEDULE = {
    'daily-scrape-all-sources': {
        'task': 'news.tasks.daily_scrape_all',
        'schedule': 86400.0,  # 24 hours (once per day)
    },
    # Other tasks run more frequently:
    'fetch-rss-feeds': {
        'task': 'news.tasks.fetch_rss_feeds',
        'schedule': 1800.0,  # Every 30 minutes
    },
    'fetch-api-feeds': {
        'task': 'news.tasks.fetch_api_feeds',
        'schedule': 3600.0,  # Every 1 hour
    },
    'fetch-scraper-feeds': {
        'task': 'news.tasks.fetch_scraper_feeds',
        'schedule': 7200.0,  # Every 2 hours
    },
}
```

**What runs automatically:**
- **Daily**: Full scrape of all sources (once per day)
- **Every 30 min**: RSS feeds only
- **Every 1 hour**: API feeds only
- **Every 2 hours**: HTML scrapers only

**Best for:** Production servers, Linux/Mac users, or when you need frequent updates.

---

## Method Comparison

| Method | Setup Difficulty | Automation | Requires Redis | Best For |
|--------|------------------|------------|----------------|----------|
| **Manual Command** | ⭐ Easy | ❌ No | ❌ No | Testing, manual control |
| **Windows Task Scheduler** | ⭐⭐ Medium | ✅ Yes | ❌ No | Windows users |
| **Celery Beat** | ⭐⭐⭐ Hard | ✅ Yes | ✅ Yes | Production, frequent updates |

---

## Customizing Schedule

### Change Daily Scraping Time

#### For Windows Task Scheduler:
- Edit the task in Task Scheduler
- Change the trigger time

#### For Celery Beat:
Edit `defence_news/settings.py`:

```python
from celery.schedules import crontab

CELERY_BEAT_SCHEDULE = {
    'daily-scrape-all-sources': {
        'task': 'news.tasks.daily_scrape_all',
        # Run at 6:00 AM every day
        'schedule': crontab(hour=6, minute=0),
    },
}
```

### Change Frequency

To scrape every 12 hours instead of 24:

```python
'daily-scrape-all-sources': {
    'task': 'news.tasks.daily_scrape_all',
    'schedule': 43200.0,  # 12 hours in seconds
},
```

---

## Monitoring Daily Scraping

### Check Scraping Logs

1. **Django Admin:**
   - Go to `/admin/news/scrapelog/`
   - See all scraping operations
   - Check success/failure status

2. **Log Files:**
   - Check `logs/django.log`
   - Search for "Starting daily scrape"

3. **Command Output:**
   - If running manually, see output in terminal
   - If using Task Scheduler, check task history

### Check Results

```bash
python manage.py shell
```

```python
from news.models import Article
from django.utils import timezone
from datetime import timedelta

# Articles added in last 24 hours
yesterday = timezone.now() - timedelta(days=1)
recent = Article.objects.filter(created_at__gte=yesterday)
print(f"Articles added in last 24h: {recent.count()}")

# Latest articles
latest = Article.objects.order_by('-created_at')[:10]
for article in latest:
    print(f"{article.title} - {article.created_at}")
```

---

## Troubleshooting

### Issue: Task Scheduler Not Running

**Solution:**
- Check if Python path is correct in batch file
- Check if virtual environment is activated
- Run batch file manually to test
- Check Task Scheduler history for errors

### Issue: Celery Not Running

**Solution:**
- Make sure Redis is running: `redis-cli ping` (should return "PONG")
- Check Celery worker logs for errors
- Verify Celery beat is running
- Check `CELERY_BROKER_URL` in settings

### Issue: No Articles Being Added

**Solution:**
- Check if news sources are active in admin
- Verify RSS/API URLs are correct
- Check network connectivity
- Review scraping logs in admin panel

### Issue: Categories Not Assigned

**Solution:**
- Run categorization manually:
  ```bash
  python manage.py shell
  ```
  ```python
  from news.services.category_assigner import CategoryAssigner
  assigner = CategoryAssigner()
  result = assigner.categorize_all_uncategorized()
  print(f"Categorized {result['categorized']} articles")
  ```

---

## Quick Start Recommendation

**For Windows Users (No Redis):**
1. Use **Method 2: Windows Task Scheduler**
2. Set it to run daily at 6:00 AM
3. Test it once manually first

**For Linux/Mac or Production:**
1. Use **Method 3: Celery Beat**
2. Set up Redis
3. Start Celery worker and beat
4. Monitor logs

**For Testing/Development:**
1. Use **Method 1: Manual Command**
2. Run `python manage.py scrape_daily` when needed

---

## Summary

✅ **Daily news collection is fully automated**  
✅ **Multiple methods available** - choose what works for you  
✅ **Automatic categorization** - articles are categorized automatically  
✅ **Easy monitoring** - check logs and admin panel  

**Recommended:** Start with Windows Task Scheduler (Method 2) if you're on Windows, or Celery Beat (Method 3) for production.


# Deployment Guide

## Ubuntu Server Deployment with Nginx + Gunicorn

### Prerequisites

- Ubuntu 20.04+ server
- Root or sudo access
- Domain name (optional, for SSL)

### Step 1: System Updates

```bash
sudo apt update
sudo apt upgrade -y
```

### Step 2: Install Required Packages

```bash
sudo apt install -y python3-pip python3-venv python3-dev \
    postgresql postgresql-contrib \
    nginx \
    redis-server \
    git \
    build-essential \
    libpq-dev
```

### Step 3: Setup PostgreSQL

```bash
sudo -u postgres psql
```

In PostgreSQL shell:
```sql
CREATE DATABASE defence_news;
CREATE USER defence_news_user WITH PASSWORD 'your_secure_password';
ALTER ROLE defence_news_user SET client_encoding TO 'utf8';
ALTER ROLE defence_news_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE defence_news_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE defence_news TO defence_news_user;
\q
```

### Step 4: Setup Redis

```bash
sudo systemctl start redis-server
sudo systemctl enable redis-server
```

### Step 5: Clone and Setup Project

```bash
cd /var/www
sudo git clone <your-repo-url> defence_news
cd defence_news
sudo chown -R $USER:$USER /var/www/defence_news
```

### Step 6: Create Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip install gunicorn
```

### Step 7: Configure Environment Variables

```bash
cp .env.example .env
nano .env
```

Update with production values:
```env
SECRET_KEY=<generate-a-secure-secret-key>
DEBUG=False
ALLOWED_HOSTS=your-domain.com,www.your-domain.com
DB_NAME=defence_news
DB_USER=defence_news_user
DB_PASSWORD=your_secure_password
DB_HOST=localhost
DB_PORT=5432
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

Generate secret key:
```bash
python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'
```

### Step 8: Run Migrations

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py init_data
python manage.py collectstatic --noinput
```

### Step 9: Create Logs Directory

```bash
mkdir -p logs
chmod 755 logs
```

### Step 10: Setup Gunicorn Systemd Service

Create `/etc/systemd/system/defence-news.service`:

```ini
[Unit]
Description=Defence News Gunicorn daemon
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/defence_news
Environment="PATH=/var/www/defence_news/venv/bin"
ExecStart=/var/www/defence_news/venv/bin/gunicorn \
    --workers 3 \
    --bind unix:/var/www/defence_news/defence_news.sock \
    --access-logfile /var/www/defence_news/logs/gunicorn_access.log \
    --error-logfile /var/www/defence_news/logs/gunicorn_error.log \
    defence_news.wsgi:application

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl start defence-news
sudo systemctl enable defence-news
```

### Step 11: Setup Celery Services

Create `/etc/systemd/system/celery.service`:

```ini
[Unit]
Description=Celery Service
After=network.target

[Service]
Type=forking
User=www-data
Group=www-data
WorkingDirectory=/var/www/defence_news
Environment="PATH=/var/www/defence_news/venv/bin"
ExecStart=/var/www/defence_news/venv/bin/celery -A defence_news worker --loglevel=info --logfile=/var/www/defence_news/logs/celery.log --detach
ExecStop=/bin/kill -s TERM $MAINPID
Restart=always

[Install]
WantedBy=multi-user.target
```

Create `/etc/systemd/system/celery-beat.service`:

```ini
[Unit]
Description=Celery Beat Service
After=network.target

[Service]
Type=forking
User=www-data
Group=www-data
WorkingDirectory=/var/www/defence_news
Environment="PATH=/var/www/defence_news/venv/bin"
ExecStart=/var/www/defence_news/venv/bin/celery -A defence_news beat --loglevel=info --logfile=/var/www/defence_news/logs/celery-beat.log --detach
ExecStop=/bin/kill -s TERM $MAINPID
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl start celery celery-beat
sudo systemctl enable celery celery-beat
```

### Step 12: Configure Nginx

Create `/etc/nginx/sites-available/defence_news`:

```nginx
upstream django {
    server unix:/var/www/defence_news/defence_news.sock fail_timeout=0;
}

server {
    listen 80;
    server_name your-domain.com www.your-domain.com;

    client_max_body_size 10M;

    location /static/ {
        alias /var/www/defence_news/staticfiles/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    location /media/ {
        alias /var/www/defence_news/media/;
        expires 7d;
        add_header Cache-Control "public";
    }

    location / {
        proxy_pass http://django;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_redirect off;
    }
}
```

Enable site:
```bash
sudo ln -s /etc/nginx/sites-available/defence_news /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### Step 13: Setup SSL (Let's Encrypt)

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com -d www.your-domain.com
```

### Step 14: Firewall Configuration

```bash
sudo ufw allow 'Nginx Full'
sudo ufw allow ssh
sudo ufw enable
```

### Step 15: Verify Services

```bash
sudo systemctl status defence-news
sudo systemctl status celery
sudo systemctl status celery-beat
sudo systemctl status nginx
```

### Troubleshooting

**Check logs:**
```bash
# Gunicorn
sudo journalctl -u defence-news -f

# Celery
tail -f /var/www/defence_news/logs/celery.log

# Nginx
sudo tail -f /var/log/nginx/error.log
```

**Restart services:**
```bash
sudo systemctl restart defence-news
sudo systemctl restart celery celery-beat
sudo systemctl restart nginx
```

**Check socket permissions:**
```bash
sudo chown www-data:www-data /var/www/defence_news/defence_news.sock
sudo chmod 660 /var/www/defence_news/defence_news.sock
```

## Docker Deployment

See `docker-compose.yml` for Docker setup. Run:

```bash
docker-compose up -d
docker-compose exec web python manage.py migrate
docker-compose exec web python manage.py createsuperuser
docker-compose exec web python manage.py init_data
```

## Monitoring

Consider setting up:
- Log rotation for application logs
- Monitoring tools (e.g., Sentry for error tracking)
- Backup scripts for database
- Health check endpoints


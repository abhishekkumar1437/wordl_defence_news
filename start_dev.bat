@echo off
REM Quick start script for Windows development

echo Starting World Defence News Development Environment...

REM Check if virtual environment exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Install dependencies
echo Installing dependencies...
pip install -r requirements.txt

REM Check if .env exists
if not exist ".env" (
    echo Creating .env file from example...
    copy .env.example .env
    echo Please update .env with your configuration
)

REM Run migrations
echo Running migrations...
python manage.py migrate

REM Collect static files
echo Collecting static files...
python manage.py collectstatic --noinput

REM Create logs directory
if not exist "logs" mkdir logs

echo.
echo Setup complete!
echo.
echo To start the development server:
echo   python manage.py runserver
echo.
echo In separate terminals, start:
echo   redis-server
echo   celery -A defence_news worker --loglevel=info
echo   celery -A defence_news beat --loglevel=info
echo.

pause


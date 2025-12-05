# This will make sure the app is always imported when Django starts
# Celery import is optional - only import if celery is installed
try:
    from .celery import app as celery_app
    __all__ = ('celery_app',)
except ImportError:
    # Celery not installed, skip
    __all__ = ()


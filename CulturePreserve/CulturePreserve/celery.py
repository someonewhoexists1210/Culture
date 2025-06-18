import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'CulturePreserve.settings')

app = Celery('CulturePreserve', broker=os.getenv("UPSTASH_REDIS_URL"))
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

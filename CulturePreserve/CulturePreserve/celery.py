import os
from celery import Celery

# Set default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'CulturePreserve.settings')

# Instantiate Celery app
app = Celery('CulturePreserve')

# Use Django settings, prefixed with 'CELERY_'
app.config_from_object('django.conf:settings', namespace='CELERY')

# Automatically find tasks in any installed apps
app.autodiscover_tasks()

# Optional debug task
@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')

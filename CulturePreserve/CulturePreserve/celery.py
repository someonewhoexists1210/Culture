from celery import Celery

app = Celery(
    'CulturePreserve',
    broker='pyamqp://vira:abc@localhost/v1',
    backend=None,
)
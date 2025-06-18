from celery import shared_task
from core.models import LibraryObject
from .aiApp import process_uploaded_files

@shared_task(bind=True)
def async_process_uploaded_files(self, uniqueID):
    try:
        obj = LibraryObject.objects.get(uniqueID=uniqueID)
        obj.status = 'PENDING'
        obj.save()

        process_uploaded_files(uniqueID)

    except Exception as e:
        obj.status = 'ERRORED'
        obj.rejected_reason = str(e)
        obj.save()
        raise

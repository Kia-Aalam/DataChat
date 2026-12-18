import uuid

from django.conf import settings
from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver


class Dataset(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="datasets")
    name = models.CharField(max_length=100)
    db_path = models.CharField(max_length=500)
    row_count = models.IntegerField()
    column_count = models.IntegerField()
    columns = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)


@receiver(post_delete, sender=Dataset)
def remove_file(sender, instance, **kwargs):
    from pathlib import Path
    Path(instance.db_path).unlink(missing_ok=True)

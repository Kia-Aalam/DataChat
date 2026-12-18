import uuid

from django.db import models


class Question(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dataset = models.ForeignKey("datasets.Dataset", models.CASCADE, related_name="questions")
    text = models.CharField(max_length=500)
    sql = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=[(s, s) for s in ("success", "failed", "refused")])
    error_message = models.TextField(blank=True)
    result = models.JSONField(default=dict)
    chart = models.JSONField(null=True, blank=True)
    attempts = models.IntegerField(default=0)
    duration_ms = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

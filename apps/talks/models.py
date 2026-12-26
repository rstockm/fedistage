import uuid

from django.conf import settings
from django.db import models


class Talk(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="talks")
    created_at = models.DateTimeField(auto_now_add=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)
    current = models.ForeignKey("Version", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    # Public announcement post of the presenter; empty until announced.
    status_base = models.URLField(blank=True)  # e.g. https://social.example
    status_id = models.CharField(max_length=64, blank=True)
    status_uri = models.URLField(max_length=500, blank=True)
    status_url = models.URLField(max_length=500, blank=True)


class Version(models.Model):
    """A draft until `number` is set; published versions are immutable."""

    class State(models.TextChoices):
        QUEUED = "queued"
        PROCESSING = "processing"
        READY = "ready"
        FAILED = "failed"
        PUBLISHED = "published"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    talk = models.ForeignKey(Talk, on_delete=models.CASCADE, related_name="versions")
    number = models.PositiveIntegerField(null=True, blank=True)
    title = models.CharField(max_length=200)
    language = models.CharField(max_length=2, default="de")
    source_name = models.CharField(max_length=255)
    state = models.CharField(max_length=12, choices=State.choices, default=State.QUEUED)
    error = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["talk", "number"], name="unique_version_number")]


class Slide(models.Model):
    version = models.ForeignKey(Version, on_delete=models.CASCADE, related_name="slides")
    position = models.PositiveIntegerField()
    text = models.TextField(blank=True)
    alt_text = models.CharField(max_length=1000, blank=True)

    class Meta:
        ordering = ["position"]
        constraints = [models.UniqueConstraint(fields=["version", "position"], name="unique_slide_position")]


class SlidePost(models.Model):
    """Fediverse post that ties a conversation branch to a fixed slide."""

    class Kind(models.TextChoices):
        IMAGE = "image"  # presenter posted the slide as picture
        QUESTION = "question"  # visitor asked about a slide without picture post

    slide = models.ForeignKey(Slide, on_delete=models.CASCADE, related_name="posts")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    uri = models.URLField(max_length=500, unique=True)
    url = models.URLField(max_length=500, blank=True)


class MaterialOffer(models.Model):
    class State(models.TextChoices):
        PENDING = "pending"
        ACCEPTED = "accepted"

    talk = models.ForeignKey(Talk, on_delete=models.CASCADE, related_name="offers")
    slide = models.ForeignKey(Slide, null=True, blank=True, on_delete=models.CASCADE, related_name="offers")
    sender_acct = models.CharField(max_length=320)  # name@domain, verified
    sender_url = models.URLField(max_length=500)
    link = models.URLField(max_length=1000)
    state = models.CharField(max_length=10, choices=State.choices, default=State.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

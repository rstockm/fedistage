import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from . import dates, licenses


class Event(models.Model):
    """A conference or meeting, shared by all talks given there."""

    name = models.CharField(max_length=200)
    key = models.CharField(max_length=400, unique=True)  # name without case, see events.key
    start = models.CharField(max_length=10, blank=True)  # like Talk.date
    end = models.CharField(max_length=10, blank=True)
    place = models.CharField(max_length=200, blank=True)
    website = models.URLField(max_length=500, blank=True)
    hashtag = models.CharField(max_length=100, blank=True)  # without '#'
    wikidata_id = models.CharField(max_length=16, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    def __str__(self):
        return self.name


class Talk(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="talks")
    created_at = models.DateTimeField(auto_now_add=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)
    current = models.ForeignKey("Version", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    # These apply to all versions and can be corrected after publication.
    # The default is also in the database, so that the previous release can still insert talks.
    subtitle = models.CharField(max_length=200, blank=True, default="", db_default="")
    date = models.CharField(max_length=10, blank=True)  # 2009, 2009-03 or 2009-03-25, see dates.py
    event = models.CharField(max_length=200, blank=True)  # always the name of `occasion`
    hashtag = models.CharField(max_length=100, blank=True)  # of this talk, without "#"
    occasion = models.ForeignKey(
        Event, null=True, blank=True, on_delete=models.SET_NULL, related_name="talks"
    )
    description = models.TextField(max_length=5000, blank=True)
    tags = models.CharField(max_length=500, blank=True)  # separated by commas
    # Public announcement post of the presenter; empty until announced.
    status_base = models.URLField(blank=True)  # e.g. https://social.example
    status_id = models.CharField(max_length=64, blank=True)
    status_uri = models.URLField(max_length=500, blank=True)
    status_url = models.URLField(max_length=500, blank=True)

    @property
    def tag_list(self) -> list[str]:
        return [tag for tag in self.tags.split(", ") if tag]

    @property
    def co_speakers(self) -> list["Speaker"]:
        """Those who agreed to be named, in the order they were added."""
        return [person for person in self.speakers.all() if person.state in Speaker.PUBLIC]

    @property
    def when(self) -> dates.Shown | None:
        """Day of the talk, otherwise of its upload. The order in views_public follows the same rule."""
        if self.date:
            return dates.Shown(self.date, dates.label(self.date), uploaded=False)
        source = getattr(self, "origin", None) or self.current
        if source is None:
            return None
        day = timezone.localdate(source.published_at).isoformat()
        return dates.Shown(day, dates.label(day), uploaded=True)


class Speaker(models.Model):
    """Somebody who gives the talk together with its owner. The key is their personal link (ADR-0021)."""

    class State(models.TextChoices):
        OPEN = "open"
        AGREED = "agreed"  # answered through the link
        VOUCHED = "vouched"  # the owner says that they agreed
        DECLINED = "declined"

    PUBLIC = (State.AGREED, State.VOUCHED)

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    talk = models.ForeignKey(Talk, on_delete=models.CASCADE, related_name="speakers")
    name = models.CharField(max_length=100)
    acct = models.CharField(max_length=320, blank=True)  # name@domain, verified; empty without account
    state = models.CharField(max_length=10, choices=State.choices, default=State.OPEN)
    answered_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["talk", "acct"], condition=~models.Q(acct=""), name="unique_speaker_account"
            )
        ]


class Origin(models.Model):
    """Where an imported talk was published before, with the final numbers from there."""

    talk = models.OneToOneField(Talk, on_delete=models.CASCADE, related_name="origin")
    service = models.CharField(max_length=50)
    url = models.URLField(max_length=500, unique=True)
    published_at = models.DateTimeField()
    views = models.PositiveIntegerField(default=0)
    likes = models.PositiveIntegerField(default=0)
    downloads = models.PositiveIntegerField(default=0)
    counted_at = models.DateTimeField()


class DeletedOrigin(models.Model):
    """Address of an imported talk that was deleted, so that the import does not bring it back."""

    url = models.URLField(max_length=500, unique=True)
    deleted_at = models.DateTimeField(auto_now_add=True)


class Version(models.Model):
    """A draft until `number` is set; then file, slides and reading text are immutable.

    Title, language, license and image descriptions can be corrected, see `publishing.correct`.
    """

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
    # A key of licenses.BY_KEY. Empty: none given, as for talks from before this field and for imports.
    # The default is also in the database, so that the previous release can still insert versions.
    license = models.CharField(max_length=16, blank=True, default="", db_default="")
    source_name = models.CharField(max_length=255)
    state = models.CharField(max_length=12, choices=State.choices, default=State.QUEUED)
    error = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["talk", "number"], name="unique_version_number")]

    @property
    def terms(self) -> licenses.License | None:
        return licenses.BY_KEY.get(self.license)


class Slide(models.Model):
    version = models.ForeignKey(Version, on_delete=models.CASCADE, related_name="slides")
    position = models.PositiveIntegerField()
    text = models.TextField(blank=True)
    alt_text = models.CharField(max_length=1000, blank=True)

    class Meta:
        ordering = ["position"]
        constraints = [models.UniqueConstraint(fields=["version", "position"], name="unique_slide_position")]


class SlidePost(models.Model):
    """Fediverse post of a fixed slide."""

    class Kind(models.TextChoices):
        IMAGE = "image"  # presenter posted the slide as picture
        QUESTION = "question"  # no longer written; comments belong to the talk

    slide = models.ForeignKey(Slide, on_delete=models.CASCADE, related_name="posts")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    uri = models.URLField(max_length=500, unique=True)
    url = models.URLField(max_length=500, blank=True)


class Hidden(models.Model):
    """A post or account that must not appear under the hashtag of this talk."""

    class Kind(models.TextChoices):
        POST = "post"  # value: URI of the post
        ACCOUNT = "account"  # value: name@domain without case

    talk = models.ForeignKey(Talk, on_delete=models.CASCADE, related_name="hidden")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    value = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [models.UniqueConstraint(fields=["talk", "kind", "value"], name="unique_hidden")]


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

from django.db import models


class OAuthClient(models.Model):
    """One registered application per home server."""

    base = models.URLField(unique=True)
    redirect_uri = models.URLField()
    client_id = models.CharField(max_length=200)
    client_secret = models.CharField(max_length=200)
    scopes = models.CharField(max_length=200)

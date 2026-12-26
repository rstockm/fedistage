class FediError(Exception):
    """Any failure talking to a Fediverse server. The message is safe to show to users."""

    def __init__(self, message: str, *, status: int | None = None):
        super().__init__(message)
        self.message = message
        self.status = status  # HTTP status, if the remote server answered

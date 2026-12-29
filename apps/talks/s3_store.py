"""S3-compatible store for presentation files. Needs the optional extra `s3`."""

import shutil
import tempfile

from boto3.s3.transfer import TransferConfig
from botocore.config import Config
from botocore.exceptions import ClientError
from django.core.files import File
from storages.backends.s3 import S3Storage

MAX_MEMORY_BYTES = 16 * 1024 * 1024  # larger files (originals) go to a temporary file


class S3Store(S3Storage):
    def __init__(self, *, addressing_style, **options):
        super().__init__(
            client_config=Config(
                signature_version="s3v4",
                s3={"addressing_style": addressing_style},
                connect_timeout=5,
                read_timeout=20,
                retries={"total_max_attempts": 2, "mode": "standard"},
                # Not every S3-compatible service knows the newer checksums.
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
            ),
            transfer_config=TransferConfig(use_threads=False),
            # Never pick up AWS credentials that happen to be on the host.
            security_token=None,
            session_profile=None,
            default_acl=None,
            file_overwrite=True,
            **options,
        )

    def _get(self, connection, name):
        key = self._normalize_name(name)
        return connection.meta.client.get_object(Bucket=self.bucket_name, Key=key)["Body"]

    def _open(self, name, mode="rb"):
        """One request per file; the base class needs three."""
        try:
            body = self._get(self.connection, name)
        except ClientError as error:
            if error.response["Error"]["Code"] == "NoSuchKey":
                raise FileNotFoundError(name) from None
            raise
        content = tempfile.SpooledTemporaryFile(max_size=MAX_MEMORY_BYTES)
        shutil.copyfileobj(body, content)
        content.seek(0)
        return File(content, name)

    def is_public(self, name) -> bool:
        """Whether the file can be read through the S3 address without credentials."""
        try:
            self._get(self.unsigned_connection, name).close()
        except ClientError as error:
            # Only a real refusal proves that the file is private; an outage proves nothing.
            if error.response["ResponseMetadata"]["HTTPStatusCode"] in (401, 403):
                return False
            raise
        return True

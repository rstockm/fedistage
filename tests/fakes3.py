"""Small S3 imitation: path-style objects, multipart uploads, and the failures we care about."""

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

BUCKET = "vortraege"
KEY_ID = "GKtest"


class FakeS3:
    def __init__(self):
        self.objects = {}
        self.uploads = {}
        self.requests = []
        self.public = self.down = self.corrupt = False
        self.fail_next = 0  # so many requests get a 503
        self.anonymous_status = 403
        self.release = threading.Event()  # clear it to let requests hang
        self.release.set()
        handler = type("Handler", (_Handler,), {"fake": self})
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.server.daemon_threads = True
        self.server.block_on_close = False
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.release.set()
        self.server.shutdown()
        self.server.server_close()


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    fake: FakeS3

    def log_message(self, *args):
        pass

    def _answer(self, status, body=b"", headers=()):
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _error(self, status, code):
        self._answer(status, f"<Error><Code>{code}</Code><Message>{code}</Message></Error>".encode())

    def _handle(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        fake, url = self.fake, urlsplit(self.path)
        query = parse_qs(url.query, keep_blank_values=True)
        fake.requests.append((self.command, url.path))
        fake.release.wait(30)
        if fake.fail_next:
            fake.fail_next -= 1
            return self._error(503, "ServiceUnavailable")
        if fake.down:
            return self._error(503, "ServiceUnavailable")
        authorization = self.headers.get("Authorization", "")
        if f"Credential={KEY_ID}/" not in authorization and not (fake.public and self.command == "GET"):
            return self._error(403 if authorization else fake.anonymous_status, "AccessDenied")
        # Stricter than most services: the client must not rely on the newer checksums.
        if any(name.lower().startswith("x-amz-checksum") for name in self.headers):
            return self._error(400, "InvalidRequest")
        bucket, _, key = unquote(url.path).lstrip("/").partition("/")
        if bucket != BUCKET:
            return self._error(404, "NoSuchBucket")
        getattr(self, f"_{self.command.lower()}")(key, query, body)

    do_GET = do_HEAD = do_PUT = do_POST = do_DELETE = _handle

    def _get(self, key, query, body):
        if key not in self.fake.objects:
            return self._error(404, "NoSuchKey")
        self._answer(200, self.fake.objects[key], [("ETag", '"x"')])

    _head = _get

    def _put(self, key, query, body):
        if "uploadId" in query:
            self.fake.uploads[query["uploadId"][0]][int(query["partNumber"][0])] = body
        else:
            self.fake.objects[key] = b"\0" * len(body) if self.fake.corrupt else body
        self._answer(200, headers=[("ETag", '"x"')])

    def _post(self, key, query, body):
        if "uploads" in query:
            upload = str(len(self.fake.uploads) + 1)
            self.fake.uploads[upload] = {}
            xml = f"<InitiateMultipartUpload><UploadId>{upload}</UploadId></InitiateMultipartUpload>"
        else:
            parts = self.fake.uploads.pop(query["uploadId"][0])
            self.fake.objects[key] = b"".join(parts[number] for number in sorted(parts))
            xml = "<CompleteMultipartUpload><ETag>x</ETag></CompleteMultipartUpload>"
        self._answer(200, xml.encode())

    def _delete(self, key, query, body):
        self.fake.objects.pop(key, None)
        self._answer(204)

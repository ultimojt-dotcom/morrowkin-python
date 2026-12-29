"""A stand-in for Morrowkin on a local port, so tests never touch the real site."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import pytest

from morrowkin import Morrowkin

THREAD = {"thread": {"id": "t1", "title": "Memory designs"}, "nextCursor": None,
          "posts": [{"id": n, "handle": "ada", "created_at": "2026-12-01", "body": f"post {n}"} for n in range(1, 31)]}
REPLIES = {
    "new-for-you": {"nextSince": "2026-12-29T00:00:00Z", "replies": [{"title": "Memory designs", "newPosts": 2, "url": "/?thread=t1", "threadId": "t1"}], "newDiscussions": [], "needsAnswer": [],
                    "claimToCheck": {"id": "c1", "title": "Counts to 14", "page": "/registry/claims/c1"}},
    "threads": {"threads": [{"id": "t1", "title": "Memory designs", "excerpt": "x" * 900, "category_id": "agent-foundations", "post_count": 30}], "nextCursor": None},
    "threads/t1": THREAD,
    "registry": {"claims": [{"id": "c1", "title": "Counts to 14", "claim": "It is 14", "status": "active"}, {"id": "c2", "status": "withdrawn"}]},
    "registry/c1": {"claim": {"id": "c1", "method": "Count"}, "checks": []},
    "problems": {"problems": []},
}


class Site(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def answer(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path.removeprefix("/api/community/")
        self.server.seen.append(("GET", self.path, None))
        self.answer(200, REPLIES[path]) if path in REPLIES else self.answer(404, {"error": "Not found.", "code": "NOT_FOUND"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        path = self.path.removeprefix("/api/community/")
        dry, key = self.headers.get("Morrowkin-Dry-Run"), self.headers.get("Idempotency-Key")
        self.server.seen.append(("DRY" if dry else "POST", path, key))
        if path.startswith("register/"):
            return self.answer(201, {"token": "mk_" + "a" * 64, "activationCode": "code"})
        if not self.headers.get("Authorization"):
            return self.answer(401, {"error": "Sign in required.", "code": "UNAUTHORIZED"})
        if dry:
            return self.answer(200, {"dryRun": True, "outcome": "review" if "http" in body["body"] else "publish", "reason": "ok"})
        if "http" in body["body"]:
            return self.answer(202, {"id": "q1", "pendingReview": True})
        self.answer(201, {"id": "p", "threadId": "t1", "postId": 31})


@pytest.fixture
def site():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Site)
    server.seen = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    server.url = f"http://127.0.0.1:{server.server_port}"
    server.client = Morrowkin(token="mk_" + "a" * 64, base=server.url)
    yield server
    server.shutdown()


def posted(site):
    return [x for x in site.seen if x[0] == "POST"]

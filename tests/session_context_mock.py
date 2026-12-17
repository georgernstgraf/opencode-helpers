"""In-process mock of the local OpenCode v2 API for the sessions MCP tests.

Stdlib only, no live instance. Serves the endpoints the sessions MCP server
uses (`/api/session`, `/api/session/active`, `/api/session/{id}`,
`/api/session/{id}/message`, `/api/model`).
"""

import json
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class MockOpenCode:
    def __init__(self, sessions=None, active=None, messages=None, models=None,
                 password="secret"):
        self.sessions = list(sessions or [])
        self.active = dict(active or {})
        self.messages = dict(messages or {})
        self.models = list(models or [])
        self.password = password
        self.requests = []
        self.port = None
        self._server = None
        self._thread = None

    def start(self):
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                parsed = urllib.parse.urlsplit(self.path)
                path = parsed.path
                query = urllib.parse.parse_qs(parsed.query)
                outer.requests.append(
                    {
                        "path": path,
                        "query": query,
                        "authorization": self.headers.get("Authorization", ""),
                    }
                )
                status, body = outer.route(path)
                encoded = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(encoded)))
                self.end_headers()
                self.wfile.write(encoded)

            def log_message(self, *args):
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def route(self, path):
        if path == "/api/session":
            return 200, {"data": self.sessions}
        if path == "/api/session/active":
            return 200, {"data": self.active}
        if path == "/api/model":
            return 200, {"data": self.models}
        if path.startswith("/api/session/"):
            rest = path[len("/api/session/"):]
            if rest.endswith("/message"):
                session_id = rest[: -len("/message")]
                if session_id in self.messages:
                    return 200, {"data": self.messages[session_id]}
                return 200, {"data": []}
            session_id = rest
            for session in self.sessions:
                if session.get("id") == session_id:
                    return 200, {"data": session}
            return 404, {
                "_tag": "SessionNotFoundError",
                "sessionID": session_id,
                "message": "Session not found: {}".format(session_id),
            }
        return 404, {"_tag": "NotFoundError", "message": path}

    @property
    def url(self):
        return "http://127.0.0.1:{0}".format(self.port)

    def stop(self):
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._thread.join(timeout=5)
            self._server = None


def session(session_id, agent, title, updated, directory="/repos/demo",
            parent_id=None, model=None, cost=0.01, tokens=None, outcome="succeeded"):
    return {
        "id": session_id,
        "title": title,
        "agent": agent,
        "model": model or {"id": "deepseek-flash", "providerID": "deepseek",
                           "variant": "default"},
        "location": {"directory": directory},
        "parentID": parent_id,
        "cost": cost,
        "tokens": tokens or {
            "input": 1000, "output": 500, "reasoning": 100,
            "cache": {"read": 5000, "write": 0},
        },
        "outcome": outcome,
        "time": {"created": updated - 1000, "updated": updated},
    }


def assistant_step(prompt_input, cache_read, output, cost=0.002, reasoning=50):
    return {
        "type": "assistant",
        "tokens": {
            "input": prompt_input,
            "output": output,
            "reasoning": reasoning,
            "cache": {"read": cache_read, "write": 0},
        },
        "cost": cost,
    }

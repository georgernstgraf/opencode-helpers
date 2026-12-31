"""In-process mock of the local OpenCode v2 API for the sessions MCP tests.

Stdlib only, no live instance. Serves the endpoints the sessions MCP server
uses (`/api/session`, `/api/session/active`, `/api/session/{id}`,
`/api/session/{id}/message`, `/api/session/{id}/compact`, `/api/model`).

The compact endpoint mirrors the measured contract: the POST needs a JSON
object body, answers with the ack (the id of the stored compaction message)
and the compaction itself runs afterwards — `compactions` scripts how the
stored message appears on the message reads that follow.
"""

import json
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class MockOpenCode:
    def __init__(self, sessions=None, active=None, messages=None, models=None,
                 password="secret", compactions=None):
        self.sessions = list(sessions or [])
        self.active = dict(active or {})
        self.messages = dict(messages or {})
        self.models = list(models or [])
        self.password = password
        # session id -> script, see `compaction_script()`
        self.compactions = dict(compactions or {})
        self.requests = []
        self.acks = []
        # session id -> (first, last): the message reads numbered first..last
        # after the compact POST (1 = the first poll; last None = every later
        # read) fail with a 500
        self.fail_message_reads = {}
        self.port = None
        self._reads_since_post = {}
        self._records = {}
        self._server = None
        self._thread = None

    def start(self):
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self._serve(b"")

            def do_POST(self):
                length = int(self.headers.get("Content-Length") or 0)
                self._serve(self.rfile.read(length))

            def _serve(self, body):
                parsed = urllib.parse.urlsplit(self.path)
                query = urllib.parse.parse_qs(parsed.query)
                outer.requests.append(
                    {
                        "method": self.command,
                        "path": parsed.path,
                        "query": query,
                        "authorization": self.headers.get("Authorization", ""),
                        "content_type": self.headers.get("Content-Type", ""),
                        "body": body.decode("utf-8", "replace"),
                    }
                )
                status, payload = outer.route(self.command, parsed.path, query, body)
                encoded = json.dumps(payload).encode()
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

    def route(self, method, path, query, body=b""):
        if path == "/api/session":
            return 200, {"data": self.sessions}
        if path == "/api/session/active":
            return 200, {"data": self.active}
        if path == "/api/model":
            return 200, {"data": self.models}
        if path == "/api/failure":
            # only for the error mapping of the client
            return 500, {"_tag": "TestCase", "message": "boom"}
        if path.startswith("/api/session/"):
            rest = path[len("/api/session/"):]
            if rest.endswith("/message"):
                session_id = rest[: -len("/message")]
                window = self.message_window(session_id, query)
                if isinstance(window, tuple):
                    return window  # a rejected query or a failing read
                return 200, {"data": window}
            if rest.endswith("/compact"):
                return self.compact(method, rest[: -len("/compact")], body)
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

    def message_window(self, session_id, query):
        """The stored messages, honouring `order` (default desc) and `limit`.

        Returns a list, or (status, payload) when the query is rejected as the
        server does — limit 1–200, order asc or desc — or when the read is set
        to fail (`fail_message_reads`).
        """
        order = (query.get("order") or ["desc"])[-1]
        try:
            limit = int((query.get("limit") or [0])[-1])
        except ValueError:
            limit = 0
        if order not in ("asc", "desc"):
            return self._invalid('Expected "asc" | "desc"', "order")
        if not 1 <= limit <= 200:
            return self._invalid(
                "Expected a value greater than or equal to 1"
                if limit < 1 else "Expected a value less than or equal to 200",
                "limit",
            )
        reads = self._advance_compaction(session_id)
        failing = self.fail_message_reads.get(session_id)
        if reads is not None and failing is not None and (
            failing[0] <= reads and (failing[1] is None or reads <= failing[1])
        ):
            return 500, {"_tag": "TestCase", "message": "boom"}
        messages = list(self.messages.get(session_id) or [])
        if order != "asc":
            messages.reverse()
        return messages[:limit]

    @staticmethod
    def _invalid(message, field):
        return 400, {
            "_tag": "InvalidRequestError",
            "message": '{}\n  at ["{}"]'.format(message, field),
            "kind": "Query",
        }

    def compact(self, method, session_id, body):
        """POST /api/session/{id}/compact: validate, ack, start the script."""
        if method != "POST":
            return 404, {"_tag": "NotFoundError", "message": "POST only"}
        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            payload = None
        if not isinstance(payload, dict):
            return 400, {
                "_tag": "InvalidRequestError",
                "message": "Expected a valid JSON body",
                "kind": "Payload",
            }
        if session_id not in {session.get("id") for session in self.sessions}:
            return 404, {
                "_tag": "SessionNotFoundError",
                "sessionID": session_id,
                "message": "Session not found: {}".format(session_id),
            }
        spec = self.compactions.setdefault(
            session_id, compaction_script("msg_compact_" + session_id, keep_id=None)
        )
        self._reads_since_post[session_id] = 0
        ack = {
            "data": {
                "id": spec["id"],
                "sessionID": session_id,
                "time": {"created": 1798732521778},
                "type": "compaction",
                "payload": {},
                "delivery": "steer",
            }
        }
        self.acks.append(ack)
        return 200, ack

    def _advance_compaction(self, session_id):
        """Every message read after a compact POST moves the script one step.

        Returns how many reads the session has had since its POST, or None
        when there was none.
        """
        reads = self._reads_since_post.get(session_id)
        if reads is None:
            return None
        self._reads_since_post[session_id] = reads + 1
        spec = self.compactions[session_id]
        states = spec["states"]
        self._store_compaction(session_id, states[min(reads + 1, len(states)) - 1])
        return reads + 1

    def _store_compaction(self, session_id, state):
        """Append the compaction message (as the server does) and set its state."""
        if state is None:
            return
        spec = self.compactions[session_id]
        record = self._records.get(session_id)
        if record is None:
            record = {}
            self._records[session_id] = record
            self.messages.setdefault(session_id, []).append(record)
        record.clear()
        record.update(compaction_message(spec, state))

    @property
    def posts(self):
        """Every POST the mock received, in order."""
        return [request for request in self.requests if request["method"] == "POST"]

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


def message(message_id, kind, **fields):
    """A stored message with an id (`metadata.keepID` points at one)."""
    return dict({"id": message_id, "type": kind}, **fields)


def assistant_step(prompt_input, cache_read, output, cost=0.002, reasoning=50,
                   cache_write=0, message_id=None):
    step = {
        "type": "assistant",
        "tokens": {
            "input": prompt_input,
            "output": output,
            "reasoning": reasoning,
            "cache": {"read": cache_read, "write": cache_write},
        },
        "cost": cost,
    }
    if message_id is not None:
        step["id"] = message_id
    return step


def compaction_script(message_id, states=None, output=344, reasoning=0,
                      prompt_input=635, cache_read=40064, cost=0.000421842,
                      keep_id="msg_keep", error=None):
    """How a session's compaction behaves after the POST.

    `states` is what the stored message looks like on the reads that follow
    the POST (the last entry sticks): None = not stored yet, otherwise
    `running`, `completed` or `failed`. The other fields are the completed
    record — usage and cost of the summarizing call (some providers bill the
    summary as `reasoning`) and the `keepID`.
    """
    return {
        "id": message_id,
        "states": list(states or ["completed"]),
        "output": output,
        "reasoning": reasoning,
        "prompt_input": prompt_input,
        "cache_read": cache_read,
        "cost": cost,
        "keep_id": keep_id,
        "error": error,
    }


def compaction_message(spec, state):
    """The stored compaction message of a script, in the state `running`,
    `completed` or `failed` (usage and cost exist once it completed)."""
    record = {
        "id": spec["id"],
        "type": "compaction",
        "time": {"created": 1798732521798},
    }
    if state == "running":
        record.update({"status": "running", "summary": "", "tokens": None,
                       "cost": None, "error": None})
    elif state == "completed":
        record.update({
            "status": "completed",
            "summary": "<template>\n## Objective\n- …</template>",
            "tokens": {"cache": {"read": spec["cache_read"], "write": 0},
                       "input": spec["prompt_input"], "output": spec["output"],
                       "reasoning": spec["reasoning"]},
            "cost": spec["cost"],
            "model": {"id": "deepseek-flash", "providerID": "deepseek",
                      "variant": "default"},
            "reason": "manual",
            "metadata": ({"keepID": spec["keep_id"]} if spec["keep_id"] else {}),
        })
    else:
        record.update({
            "status": "failed",
            "reason": "manual",
            "error": spec["error"] or {"message": "Nothing to compact yet",
                                       "type": "compaction.unavailable"},
        })
    return record

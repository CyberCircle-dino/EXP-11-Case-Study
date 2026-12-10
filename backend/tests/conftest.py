import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from cryptography.fernet import Fernet

os.environ.setdefault("API_CONFIG_ENCRYPTION_KEY", Fernet.generate_key().decode())
if os.environ.get("TEST_DATABASE_URL"):
    from sqlalchemy.engine import make_url

    target = make_url(os.environ["TEST_DATABASE_URL"])
    if not target.database or not target.database.endswith("_test"):
        raise pytest.UsageError("TEST_DATABASE_URL must name a disposable database ending in _test")
    os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]


@pytest.fixture
def profile():
    from pathlib import Path

    from app.schemas.character import CharacterProfile

    return CharacterProfile.model_validate_json(
        (Path(__file__).parents[1] / "app/data/oliver.json").read_text(encoding="utf-8")
    )


@pytest.fixture
def provider():
    """A real HTTP OpenAI-compatible fixture, not a replacement for real-model evaluation."""
    state = {"calls": 0, "fail_reviews": False, "bad_auth": False, "models": []}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            state["calls"] += 1
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            state["models"].append(data["model"])
            if state["bad_auth"]:
                self.send_response(401)
                self.end_headers()
                self.wfile.write(
                    b'{"error":{"message":"invalid secret","type":"authentication_error"}}'
                )
                return
            tool = data.get("tools", [{}])[0].get("function")
            name = tool["name"] if tool else data["response_format"]["json_schema"]["name"]
            if name == "ProbeResult":
                payload = {"ok": True}
            elif name == "CaptionBatch":
                payload = {
                    "captions": [
                        "I tucked a little Christmas wish into an envelope, just for you.",
                        "I saved a golden leaf to carry a little warmth your way.",
                        "You are such a failure.",
                    ]
                }
            else:
                payload = {
                    "reviews": [
                        {
                            "caption_id": f"c{i}",
                            "status": "pass",
                            "review_complete": True,
                            "issues": [],
                            "error_code": None,
                        }
                        for i in range(1, 4)
                    ]
                }
                payload["reviews"][2].update(
                    status="off_character",
                    issues=[
                        {
                            "type": "boundary_violation",
                            "excerpt": "You are such a failure",
                            "rule_id": "B1",
                            "reason": "Belittles the reader",
                            "suggestion": "Use a gentle greeting instead",
                        }
                    ],
                )
                if state["fail_reviews"]:
                    payload = {"reviews": []}
            message = {"role": "assistant", "content": json.dumps(payload, ensure_ascii=False)}
            if tool:
                message = {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [
                        {
                            "id": "test-call",
                            "type": "function",
                            "function": {
                                "name": name,
                                "arguments": json.dumps(payload, ensure_ascii=False),
                            },
                        }
                    ],
                }
            body = json.dumps(
                {
                    "id": "chatcmpl-test",
                    "object": "chat.completion",
                    "created": 1,
                    "model": data["model"],
                    "choices": [
                        {
                            "index": 0,
                            "message": message,
                            "finish_reason": "tool_calls" if tool else "stop",
                        }
                    ],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
                }
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}"
    from app.core.config import get_settings

    previous = get_settings().model_endpoint_allowlist
    get_settings().model_endpoint_allowlist = [url]
    yield (
        {
            "base_url": f"{url}/v1",
            "model_name": "fixture-model",
            "output_method": "json_schema",
            "timeout_seconds": 5,
        },
        state,
    )
    get_settings().model_endpoint_allowlist = previous
    server.shutdown()
    server.server_close()
    thread.join()

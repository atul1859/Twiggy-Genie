import os
import sys
import threading
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
# Tests always use the in-memory database and sample data, whatever .env says.
os.environ.update(MONGO_URL="mongomock://", DATASET_DIR="", MCP_URL="http://127.0.0.1:8765/mcp",
                  EVAL_TOKEN_ENABLED="true", LLM_API_KEY="test")

from app import config, database  # noqa: E402

os.environ["MONGO_URL"] = ""
config.ORDER_STEP_SECONDS = 20


@pytest.fixture(scope="session")
def server():
    import httpx
    import uvicorn

    from app.main import app

    instance = uvicorn.Server(uvicorn.Config(app, port=8765, log_level="warning"))
    thread = threading.Thread(target=instance.run, daemon=True)
    thread.start()
    for _ in range(100):
        if instance.started:
            break
        time.sleep(0.1)
    assert instance.started
    with httpx.Client(base_url="http://127.0.0.1:8765", timeout=30) as client:
        yield client
    instance.should_exit = True
    thread.join(timeout=5)


@pytest.fixture
def new_user(server):
    def make(**profile):
        body = {"diet": "nonveg", "allergens": [], "city": "Bengaluru", "budget": 500, **profile}
        token = server.post("/api/eval/token", json=body).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        from routes.auth import user_for_token
        return headers, user_for_token(token)
    return make

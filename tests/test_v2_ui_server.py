# tests/test_v2_ui_server.py
"""
Test Suite for SPIDY Desktop UI Local Server (Phase V2.7 - Step A)
"""

import os
import sys
import pytest
from starlette.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from server.app import app, get_ram_load_pct


@pytest.fixture
def client():
    """Create a TestClient for FastAPI server endpoints."""
    return TestClient(app)


def test_status_endpoint(client):
    """Verify /api/status returns online status, personality, and hardware telemetry."""
    resp = client.get("/api/status")
    assert resp.status_code == 200
    data = resp.json()

    assert data["status"] == "online"
    assert data["personality"] in ["jarvis", "friday", "edith", "spidy"]
    assert data["tools_count"] >= 38
    assert isinstance(data["ram_pct"], int)
    assert 0 <= data["ram_pct"] <= 100
    assert "session_token" in data


def test_history_endpoint(client):
    """Verify /api/history returns recent interaction list."""
    resp = client.get("/api/history")
    assert resp.status_code == 200
    data = resp.json()
    assert "history" in data
    assert isinstance(data["history"], list)


def test_chat_post_endpoint(client):
    """Verify /api/chat accepts messages and returns assistant responses."""
    resp = client.post("/api/chat", json={"message": "system info", "voice": False})
    assert resp.status_code == 200
    data = resp.json()

    assert "user" in data
    assert data["user"] == "system info"
    assert "assistant" in data
    assert len(data["assistant"]) > 0


def test_activity_endpoint(client):
    """Verify /api/activity returns list of recent activity events."""
    resp = client.get("/api/activity")
    assert resp.status_code == 200
    data = resp.json()
    assert "activity" in data
    assert isinstance(data["activity"], list)
    assert len(data["activity"]) > 0


def test_websocket_confirmation_flow(client):
    """Verify WebSocket can dispatch and resolve interactive confirmation requests."""
    with client.websocket_connect("/ws") as ws:
        init_data = ws.receive_json()
        assert init_data["type"] == "init"
        assert "activity" in init_data

        # Simulate user sending confirmation response
        ws.send_json({
            "type": "confirmation_response",
            "request_id": "test_req_123",
            "approved": True
        })



def test_websocket_connection_and_init(client):
    """Verify /ws establishes bi-directional streaming and emits init packet."""
    with client.websocket_connect("/ws") as ws:
        init_data = ws.receive_json()
        assert init_data["type"] == "init"
        assert "personality" in init_data
        assert "voice" in init_data
        assert "history" in init_data


def test_websocket_chat_exchange(client):
    """Verify /ws processes user messages and streams back responses."""
    with client.websocket_connect("/ws") as ws:
        # Drain init
        ws.receive_json()

        # Send user message
        ws.send_json({
            "type": "user_message",
            "text": "system info",
            "speak": False,
        })

        # Expect user echo or status thinking
        msg1 = ws.receive_json()
        assert msg1["type"] in ["user_message", "status"]

        # Collect subsequent status/assistant messages
        received_types = [msg1["type"]]
        for _ in range(3):
            msg = ws.receive_json()
            received_types.append(msg["type"])
            if msg["type"] == "assistant_message":
                assert len(msg["text"]) > 0
                break

        assert "assistant_message" in received_types


def test_schedule_api_endpoints(client):
    """Verify /api/schedule GET, POST, and DELETE endpoints."""
    # List schedule
    resp = client.get("/api/schedule")
    assert resp.status_code == 200
    assert "reminders" in resp.json()

    # Create schedule item
    post_resp = client.post("/api/schedule", json={
        "text": "Daily sync test",
        "due": "in 2 hours",
        "recurring": "daily"
    })
    assert post_resp.status_code == 200
    rem = post_resp.json()["reminder"]
    rem_id = rem["id"]
    assert rem["text"] == "Daily sync test"

    # Delete schedule item
    del_resp = client.delete(f"/api/schedule/{rem_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["success"] is True


def test_workday_api_endpoints(client):
    """Verify /api/calendar and /api/email/inbox endpoints."""
    # Calendar GET
    cal_resp = client.get("/api/calendar")
    assert cal_resp.status_code == 200
    assert "events" in cal_resp.json()
    assert "agenda" in cal_resp.json()

    # Calendar POST
    create_resp = client.post("/api/calendar", json={
        "title": "API Test Sync",
        "start_time": "in 1 hour",
        "duration_minutes": 30,
        "description": "Verification meeting"
    })
    assert create_resp.status_code == 200
    evt_id = create_resp.json()["event"]["id"]

    # Calendar DELETE
    del_cal = client.delete(f"/api/calendar/{evt_id}")
    assert del_cal.status_code == 200

    # Email GET
    email_resp = client.get("/api/email/inbox")
    assert email_resp.status_code == 200
    assert "unread" in email_resp.json()
    assert "summary" in email_resp.json()


def test_plan_api_endpoint(client):
    """Verify /api/plan endpoint."""
    resp = client.post("/api/plan", json={"goal": "check git status and list files"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert "plan" in data
    assert "formatted" in data


def test_weather_endpoint(client):
    """Verify /api/weather returns live or telemetry weather metrics."""
    resp = client.get("/api/weather")
    assert resp.status_code == 200
    data = resp.json()
    assert "temp_c" in data
    assert "condition" in data
    assert "humidity" in data
    assert "wind_speed" in data
    assert "feels_like" in data
    assert "city" in data


def test_settings_endpoints(client):
    """Verify /api/settings GET and POST update personality and auto_start."""
    get_resp = client.get("/api/settings")
    assert get_resp.status_code == 200
    settings = get_resp.json()
    assert "personality" in settings
    assert "rate" in settings
    assert "auto_start" in settings

    # Update personality and rate
    post_resp = client.post("/api/settings", json={"personality": "spidy", "rate": "+18%"})
    assert post_resp.status_code == 200
    res_data = post_resp.json()
    assert res_data["personality"] == "spidy"
    assert res_data["rate"] == "+18%"


def test_memory_api_endpoints(client):
    """Verify /api/memory GET, POST, and DELETE endpoints."""
    # List memories
    get_resp = client.get("/api/memory")
    assert get_resp.status_code == 200
    assert "memories" in get_resp.json()

    # Create memory
    post_resp = client.post("/api/memory", json={"text": "User prefers dark mode and Python 3.13", "category": "preference"})
    assert post_resp.status_code == 200
    mem = post_resp.json()["memory"]
    mem_id = mem["id"]
    assert "dark mode" in mem["text"]

    # Delete memory
    del_resp = client.delete(f"/api/memory/{mem_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["success"] is True


def test_audit_api_endpoint(client):
    """Verify /api/audit/full returns recent logged events."""
    resp = client.get("/api/audit/full?limit=20")
    assert resp.status_code == 200
    data = resp.json()
    assert "entries" in data
    assert isinstance(data["entries"], list)


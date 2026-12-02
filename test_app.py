from fastapi.testclient import TestClient

from app import app, detect_language


client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_home():
    response = client.get("/")
    assert response.status_code == 200
    assert "Natural AI" in response.text


def test_language_detection():
    assert detect_language("Enakku hospital poganum") == "ta-IN"
    assert detect_language("मुझे अस्पताल जाना है") == "hi-IN"
    assert detect_language("I need directions") == "en-IN"


def test_emergency_in_tamil():
    response = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "எனக்கு ambulance வேண்டும்"}],
        "language": "ta-IN",
    })
    assert response.status_code == 200
    assert response.json()["emergency"] is True
    assert "112" in response.json()["reply"]


def test_emergency_in_english():
    response = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "I have fallen and need help"}],
        "language": "en-IN",
    })
    assert response.status_code == 200
    assert response.json()["emergency"] is True


def test_preferences_round_trip():
    update = client.put("/api/preferences", json={"language": "hi-IN", "voice_replies": True})
    assert update.status_code == 200
    assert update.json()["language"] == "hi-IN"


def test_reminder_round_trip():
    create = client.post("/api/reminders", json={"text": "Take medicine", "remind_at": "2026-12-03T09:00:00"})
    assert create.status_code == 200
    reminder_id = create.json()["id"]

    listing = client.get("/api/reminders")
    assert listing.status_code == 200
    assert any(item["id"] == reminder_id for item in listing.json()["reminders"])

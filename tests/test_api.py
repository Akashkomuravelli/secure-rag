from fastapi.testclient import TestClient
from app.main import app


def test_health():
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}


def test_missing_key_rejected():
    with TestClient(app) as client:
        assert client.get("/whoami").status_code == 401


def test_wrong_key_rejected():
    with TestClient(app) as client:
        r = client.get("/whoami", headers={"X-API-Key": "wrong"})
        assert r.status_code == 401


def test_upload_requires_auth():
    with TestClient(app) as client:
        r = client.post("/upload", files={"file": ("a.pdf", b"%PDF-1.4")})
        assert r.status_code == 401
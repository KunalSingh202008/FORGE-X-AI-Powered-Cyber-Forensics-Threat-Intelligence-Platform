from fastapi.testclient import TestClient
from uuid import uuid4

from app.main import app


def test_case_lifecycle() -> None:
    with TestClient(app) as client:
        token = client.post("/api/v1/auth/register", json={"email": f"case-{uuid4().hex}@example.com", "display_name": "Case Tester", "password": "a-secure-test-password"}).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        create = client.post(
            "/api/v1/cases",
            json={"reference": f"CASE-{uuid4().hex[:12]}", "title": "Endpoint review"}, headers=headers,
        )
        assert create.status_code == 201
        case_id = create.json()["id"]

        update = client.patch(f"/api/v1/cases/{case_id}", json={"status": "archived"}, headers=headers)
        assert update.status_code == 200
        assert update.json()["status"] == "archived"

        listing = client.get("/api/v1/cases", headers=headers)
        assert listing.status_code == 200
        assert all(item["id"] != case_id for item in listing.json())

from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app


def register(client: TestClient, label: str) -> tuple[dict[str, str], str]:
    email = f"{label}-{uuid4().hex}@example.com"
    response = client.post("/api/v1/auth/register", json={"email": email, "display_name": label, "password": "a-secure-test-password"})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}, email


def test_case_member_and_log_ingestion() -> None:
    with TestClient(app) as client:
        owner_headers, _ = register(client, "Owner")
        member_headers, member_email = register(client, "Member")
        case = client.post("/api/v1/cases", headers=owner_headers, json={"reference": f"LOG-{uuid4().hex[:10]}", "title": "Log test"}).json()
        member = client.post(f"/api/v1/cases/{case['id']}/members", headers=owner_headers, json={"email": member_email, "role": "viewer"})
        payload = b"timestamp,event_type,user,host,outcome\n2026-01-02T03:04:05Z,authentication,alice,host-a,success\n"
        ingest = client.post(f"/api/v1/cases/{case['id']}/logs/ingest", headers=member_headers, files={"file": ("auth.csv", payload, "text/csv")})
        events = client.get(f"/api/v1/cases/{case['id']}/logs", headers=member_headers)

    assert member.status_code == 201
    assert ingest.status_code == 403
    assert events.status_code == 200

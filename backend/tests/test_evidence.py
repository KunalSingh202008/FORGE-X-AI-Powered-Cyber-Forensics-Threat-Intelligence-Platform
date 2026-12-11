from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app


def test_evidence_is_hashed_verified_and_statically_analyzed() -> None:
    with TestClient(app) as client:
        token = client.post("/api/v1/auth/register", json={"email": f"evidence-{uuid4().hex}@example.com", "display_name": "Evidence Tester", "password": "a-secure-test-password"}).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        case = client.post("/api/v1/cases", json={"reference": f"EVID-{uuid4().hex[:12]}", "title": "Evidence test"}, headers=headers).json()
        item = client.post(f"/api/v1/cases/{case['id']}/evidence", headers=headers, files={"file": ("sample.bin", b"MZ harmless fixture", "application/octet-stream")}).json()
        verified = client.post(f"/api/v1/cases/{case['id']}/evidence/{item['id']}/verify", headers=headers)
        analyzed = client.post(f"/api/v1/cases/{case['id']}/evidence/{item['id']}/analyze", headers=headers)

    assert verified.json()["verified"] is True
    assert analyzed.json()["metadata_json"]["signature"] == "PE/COFF executable"

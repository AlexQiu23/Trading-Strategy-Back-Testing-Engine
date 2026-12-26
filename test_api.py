import pytest
from fastapi.testclient import TestClient

import api
import jobs

GOOD = {"strategy": "sma", "ticker": "NVDA", "start": "2023-01-01", "end": "2024-01-01"}

@pytest.fixture
def client(tmp_path, monkeypatch):
    """A fake browser for the API, using an empty temporary database."""
    monkeypatch.setattr(jobs, "DB_PATH", tmp_path / "test.db")
    with TestClient(api.app) as c:
        yield c

def test_submit_then_get(client):
    response = client.post("/jobs", json=GOOD)
    assert response.status_code == 202
    job_id = response.json()["id"]

    job = client.get(f"/jobs/{job_id}").json()
    assert job["status"] == "queued"
    assert job["spec"]["params"] == {"short_window": 20, "long_window": 75}   #defaults got filled in
    assert job["spec"]["start"] == "2023-01-01"

    jobs.claim_next()
    jobs.finish(job_id, {"final_value": 100})
    job = client.get(f"/jobs/{job_id}").json()
    assert job["status"] == "done"
    assert job["result"] == {"final_value": 100}

def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "<title>Backtester</title>" in response.text

def test_unknown_job(client):
    assert client.get("/jobs/999").status_code == 404

@pytest.mark.parametrize("change", [
    {"strategy": "nope"},
    {"params": {"short_window": -5}},
    {"params": {"short_window": 80, "long_window": 20}},
    {"params": {"typo": 1}},
    {"strategy": "rsi", "params": {"oversold": 90}},
    {"ticker": "NVDA AAPL"},
    {"ticker": ""},
    {"start": "2025-01-01"},
    {"start": "not a date"},
    {"starting_cash": 0},
])
def test_bad_input_is_rejected(client, change):
    assert client.post("/jobs", json={**GOOD, **change}).status_code == 422
    assert jobs.claim_next() is None    #nothing got into the queue

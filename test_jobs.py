from concurrent.futures import ProcessPoolExecutor

import pytest

import jobs

@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Give every test its own empty database, so the real jobs.db is never touched."""
    monkeypatch.setattr(jobs, "DB_PATH", tmp_path / "test.db")
    jobs.init_db()

def claim_all(db_path):
    """What each worker process does in the race test: claim until the queue is empty."""
    jobs.DB_PATH = db_path
    claimed = []
    while (job := jobs.claim_next()) is not None:
        claimed.append(job["id"])
    return claimed

def test_job_that_works():
    job_id = jobs.submit({"ticker": "NVDA"})
    assert jobs.get(job_id)["status"] == "queued"

    assert jobs.claim_next() == {"id": job_id, "spec": {"ticker": "NVDA"}}
    assert jobs.get(job_id)["status"] == "running"

    jobs.finish(job_id, {"final_value": 123.45})
    job = jobs.get(job_id)
    assert job["status"] == "done"
    assert job["result"] == {"final_value": 123.45}

def test_job_that_fails():
    job_id = jobs.submit({})
    jobs.claim_next()
    jobs.fail(job_id, ValueError("bad ticker"))
    job = jobs.get(job_id)
    assert job["status"] == "failed"
    assert job["error"] == "bad ticker"

def test_oldest_job_goes_first():
    ids = [jobs.submit({}) for _ in range(3)]
    assert [jobs.claim_next()["id"] for _ in range(3)] == ids

def test_empty_queue_and_unknown_id():
    assert jobs.claim_next() is None
    assert jobs.get(999) is None

def test_nan_result_is_rejected():
    job_id = jobs.submit({})
    with pytest.raises(ValueError):
        jobs.finish(job_id, {"final_value": float("nan")})

def test_workers_never_claim_the_same_job():
    ids = [jobs.submit({}) for _ in range(100)]
    with ProcessPoolExecutor(4) as pool:
        results = list(pool.map(claim_all, [jobs.DB_PATH] * 4))
    claimed = [job_id for worker in results for job_id in worker]
    assert sorted(claimed) == ids      #every job claimed, and none claimed twice
    assert sum(1 for worker in results if worker) > 1   #more than one worker really took part

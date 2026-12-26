import pytest

import jobs
import runner
import worker

@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Give every test its own empty database, so the real jobs.db is never touched."""
    monkeypatch.setattr(jobs, "DB_PATH", tmp_path / "test.db")
    jobs.init_db()

def fake_run_job(spec):
    """Stands in for the real backtest, so these tests don't need the internet."""
    if spec["ticker"] == "BAD":
        raise ValueError("no price data")
    if spec["ticker"] == "STOP":
        raise KeyboardInterrupt
    if spec["ticker"] == "NAN":
        return {"final_value": float("nan")}
    return {"final_value": 100}

@pytest.fixture(autouse=True)
def fake_runner(monkeypatch):
    monkeypatch.setattr(runner, "run_job", fake_run_job)

def test_empty_queue():
    assert worker.work_once() is False

def test_saves_the_result():
    job_id = jobs.submit({"ticker": "GOOD"})
    assert worker.work_once() is True
    assert jobs.get(job_id)["status"] == "done"
    assert jobs.get(job_id)["result"] == {"final_value": 100}

def test_keeps_going_after_a_bad_job():
    bad = jobs.submit({"ticker": "BAD"})
    good = jobs.submit({"ticker": "GOOD"})
    worker.work_once()
    worker.work_once()
    assert jobs.get(bad)["status"] == "failed"
    assert jobs.get(bad)["error"] == "ValueError: no price data"
    assert jobs.get(good)["status"] == "done"

def test_result_that_cant_be_saved_is_a_failed_job():
    job_id = jobs.submit({"ticker": "NAN"})
    worker.work_once()
    assert jobs.get(job_id)["status"] == "failed"

def test_ctrl_c_marks_the_job_failed():
    job_id = jobs.submit({"ticker": "STOP"})
    with pytest.raises(KeyboardInterrupt):
        worker.work_once()
    assert jobs.get(job_id)["status"] == "failed"

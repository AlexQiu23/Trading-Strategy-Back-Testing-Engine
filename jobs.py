import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).parent / "jobs.db"   #same file no matter which folder you run from

@contextmanager
def connect():
    """Open the database, save changes if all went well, and always close it."""
    conn = sqlite3.connect(DB_PATH, timeout=30)   #if another process is writing, wait up to 30s
    conn.row_factory = sqlite3.Row                #lets us write row["status"] instead of row[1]
    try:
        with conn:                                #commits at the end, or undoes everything on an error
            yield conn
    finally:
        conn.close()

def init_db():
    """Create the jobs table if it doesn't exist yet."""
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id     INTEGER PRIMARY KEY AUTOINCREMENT,
                status TEXT NOT NULL DEFAULT 'queued',
                spec   TEXT NOT NULL,
                result TEXT,
                error  TEXT
            )
        """)

def submit(spec):
    """Add a job to the queue and return its id."""
    with connect() as conn:
        cursor = conn.execute("INSERT INTO jobs (spec) VALUES (?)", (json.dumps(spec),))
        return cursor.lastrowid

def claim_next():
    """Take the oldest queued job and mark it running. Returns None if the queue is empty."""
    #finding the job and marking it happen in ONE statement,
    #so two workers can never claim the same job
    with connect() as conn:
        row = conn.execute("""
            UPDATE jobs SET status = 'running'
            WHERE id = (SELECT id FROM jobs WHERE status = 'queued' ORDER BY id LIMIT 1)
            RETURNING id, spec
        """).fetchone()
    if row is None:
        return None
    return {"id": row["id"], "spec": json.loads(row["spec"])}

def finish(job_id, result):
    """Save the result of a job that worked."""
    text = json.dumps(result, allow_nan=False)    #NaN isn't valid JSON, so raise an error instead of saving it
    with connect() as conn:
        conn.execute("UPDATE jobs SET status = 'done', result = ? WHERE id = ?", (text, job_id))

def fail(job_id, error):
    """Save the error message of a job that crashed."""
    with connect() as conn:
        conn.execute("UPDATE jobs SET status = 'failed', error = ? WHERE id = ?", (str(error), job_id))

def get(job_id):
    """Look up one job. Returns None if the id doesn't exist."""
    with connect() as conn:
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if row is None:
        return None
    job = dict(row)
    job["spec"] = json.loads(job["spec"])
    if job["result"] is not None:
        job["result"] = json.loads(job["result"])
    return job

import os
import time

import jobs
import runner

POLL_SECONDS = 1   #how long to wait before checking an empty queue again

def work_once():
    """Claim one job and run it. Returns False if the queue was empty."""
    job = jobs.claim_next()
    if job is None:
        return False

    name = f"[worker {os.getpid()}]"      #getpid() is this process's id, so you can tell workers apart
    print(name, "started job", job["id"], flush=True)
    try:
        result = runner.run_job(job["spec"])
        jobs.finish(job["id"], result)
        print(name, "finished job", job["id"], flush=True)
    except Exception as e:                #one bad job must not kill the worker
        jobs.fail(job["id"], f"{type(e).__name__}: {e}")
        print(name, "job", job["id"], "failed:", e, flush=True)
    except KeyboardInterrupt:             #Ctrl+C in the middle of a job: don't leave it "running" forever
        jobs.fail(job["id"], "Worker was stopped before the job finished")
        raise
    return True

def main():
    jobs.init_db()
    print(f"[worker {os.getpid()}] waiting for jobs, press Ctrl+C to stop", flush=True)
    try:
        while True:
            if not work_once():
                time.sleep(POLL_SECONDS)
    except KeyboardInterrupt:
        print("Worker stopped")

if __name__ == "__main__":
    main()

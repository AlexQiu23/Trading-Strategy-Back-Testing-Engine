from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator

import jobs

#These classes describe what a valid request looks like.
#FastAPI checks every request against them and answers 422 if something is wrong.

class SMAParams(BaseModel):
    model_config = ConfigDict(extra="forbid")   #reject params that don't exist, like a typo
    short_window: int = Field(20, ge=1)         #default 20, must be >= 1
    long_window: int = Field(75, ge=1)

    @model_validator(mode="after")
    def check_order(self):
        if self.short_window >= self.long_window:
            raise ValueError("short_window must be smaller than long_window")
        return self

class RSIParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    window: int = Field(14, ge=1)
    oversold: float = Field(30, ge=0, le=100)
    overbought: float = Field(70, ge=0, le=100)

    @model_validator(mode="after")
    def check_order(self):
        if self.oversold >= self.overbought:
            raise ValueError("oversold must be smaller than overbought")
        return self

class JobRequest(BaseModel):
    """The fields every job has, whatever the strategy."""
    model_config = ConfigDict(extra="forbid")
    ticker: str = Field(pattern=r"^[A-Za-z0-9.^=-]{1,15}$")   #one ticker only, no spaces or commas
    start: date
    end: date
    starting_cash: float = Field(100000, gt=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def check_dates(self):
        if self.start >= self.end:
            raise ValueError("start must be before end")
        return self

class SMAJob(JobRequest):
    strategy: Literal["sma"]
    params: SMAParams = SMAParams()

class RSIJob(JobRequest):
    strategy: Literal["rsi"]
    params: RSIParams = RSIParams()

#"discriminator" means: look at the strategy field to decide which class to check against
AnyJob = Annotated[SMAJob | RSIJob, Field(discriminator="strategy")]

@asynccontextmanager
async def lifespan(app):
    jobs.init_db()    #runs once when the server starts
    yield

app = FastAPI(title="Backtester", lifespan=lifespan)

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(Path(__file__).parent / "index.html")   #the web page

@app.post("/jobs", status_code=202)   #202 means "accepted, but not done yet"
def submit_job(job: AnyJob):
    job_id = jobs.submit(job.model_dump(mode="json"))   #mode="json" turns dates into text
    return {"id": job_id, "status": "queued"}

@app.get("/jobs/{job_id}")
def get_job(job_id: int):
    job = jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

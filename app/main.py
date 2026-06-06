from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.schemas import AnalyzeRequest
from app.agent import analyze_incident
from app.runtime.runtime_error_runner import (
    list_runtime_cases,
    run_runtime_case,
)


app = FastAPI(
    title="Dynamic AI Log Incident Analyzer",
    version="4.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "message": "Dynamic AI Log Incident Analyzer running",
        "runtime_cases": list_runtime_cases(),
    }


@app.post("/analyze")
def analyze(request: AnalyzeRequest):
    """
    Analyze user-provided logs.
    """

    if not request.logs:
        raise HTTPException(status_code=400, detail="No logs provided.")

    report = analyze_incident(
        logs=request.logs,
        repo_path=request.repo_path,
        use_llm=request.use_llm,
    )

    return report


@app.get("/runtime-cases")
def get_runtime_cases():
    """
    Lists real runtime error cases.

    These are not hardcoded log strings.
    They execute actual sample application code and capture real exceptions.
    """

    return {
        "runtime_cases": list_runtime_cases()
    }


@app.post("/run-sample/{case_name}")
def run_sample(case_name: str):
    """
    Runs real sample code and returns the generated logs only.
    """

    try:
        logs = run_runtime_case(case_name)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return {
        "case": case_name,
        "logs": [log.model_dump() for log in logs],
    }


@app.post("/analyze/runtime/{case_name}")
def analyze_runtime_case(case_name: str, use_llm: bool = False):
    """
    Runs real sample code, captures real errors, and sends them to the analyzer.
    """

    try:
        logs = run_runtime_case(case_name)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    report = analyze_incident(
        logs=logs,
        repo_path="./sample_target_repo",
        use_llm=use_llm,
    )

    return {
        "case": case_name,
        "logs": [log.model_dump() for log in logs],
        "analysis": report,
    }
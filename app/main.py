import pandas as pd
from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from collections import Counter
import uvicorn
import re
import json

from sqlalchemy.orm import Session
from app.database import engine, Base, get_db
from app.models import DBLogEntry, DBIncident
from app.agent import agentic_analyze

# Initialize Database Tables
Base.metadata.create_all(bind=engine)

# =========================
# CONFIGURATION & MODELS
# =========================

CSV_FILE = "./shortlog.csv"

class LogEntry(BaseModel):
    timestamp: str
    message: str
    service: Optional[str] = None
    level: Optional[str] = None

class LogBatch(BaseModel):
    logs: List[LogEntry]

# =========================
# FASTAPI APP
# =========================

app = FastAPI(
    title="AI Incident Management Agent",
    version="2.0"
)

# Enable CORS for the frontend dashboard
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================
# DYNAMIC LOG PARSING
# =========================

def parse_log_message(entry: LogEntry) -> LogEntry:
    """Dynamically extracts metadata like service and level from unstructured logs."""
    message = entry.message
    parts = message.split('\t')
    if len(parts) >= 4:
        extracted_level = parts[2].strip().upper()
        if not entry.level:
            entry.level = extracted_level
        if not entry.service:
            entry.service = parts[1].strip()
            
    match = re.search(r'\[(.*?)\]([A-Z]):', message)
    if match:
        if not entry.service:
            entry.service = match.group(1).strip()
        level_code = match.group(2)
        if not entry.level:
            if level_code == 'E': entry.level = 'ERROR'
            elif level_code == 'I': entry.level = 'INFO'
            elif level_code == 'W': entry.level = 'WARNING'
            elif level_code == 'F': entry.level = 'FATAL'

    return entry

def is_incident(entry: LogEntry) -> bool:
    """Evaluates logs dynamically using semantic heuristics instead of static values."""
    if entry.level and entry.level in ["ERROR", "CRITICAL", "FATAL", "FAIL"]:
        return True
    
    error_keywords = ["error", "fail", "exception", "critical", "fatal", "timeout"]
    message_lower = entry.message.lower()
    return any(keyword in message_lower for keyword in error_keywords)

# =========================
# BACKGROUND AGENT TASK
# =========================

def background_agent_task(incident_logs: List[LogEntry], stats: dict, overall: str):
    """Runs the AI Agent and saves the results to the database asynchronously."""
    db = next(get_db())
    try:
        log_lines = []
        main_error_keyword = "Exception" # default fallback
        
        for log in incident_logs:
            svc = log.service or "UnknownService"
            lvl = log.level or "UnknownLevel"
            log_lines.append(f"{log.timestamp} | {svc} | {lvl} | {log.message}")
            
            # Simple heuristic to extract a search keyword for the agent
            if "exception" in log.message.lower() or "error" in log.message.lower():
                words = log.message.split()
                for i, w in enumerate(words):
                    if "exception" in w.lower() or "error" in w.lower():
                        main_error_keyword = " ".join(words[max(0, i-2):min(len(words), i+3)])
                        break

        log_text = "\n".join(log_lines)
        
        print("Starting Agentic Analysis in background...")
        ai_summary = agentic_analyze(db, log_text, main_error_keyword)
        
        # Save incident to database
        db_incident = DBIncident(
            overall_severity=overall,
            total_incidents=stats["total_incidents"],
            affected_services=json.dumps(stats["affected_services"]),
            severity_breakdown=json.dumps(stats["severity_breakdown"]),
            ai_analysis=ai_summary
        )
        db.add(db_incident)
        db.commit()
        print("Agentic Analysis complete and saved to database.")
    except Exception as e:
        print(f"Background task failed: {e}")
    finally:
        db.close()

# =========================
# PROCESS BATCH OF LOGS
# =========================

def process_logs(logs: List[LogEntry], background_tasks: BackgroundTasks, db: Session):
    # 1. Parse and extract metadata
    parsed_logs = [parse_log_message(log) for log in logs]
    
    # 2. Save all incoming logs to the database for the dashboard stream
    for log in parsed_logs:
        db_log = DBLogEntry(
            timestamp=log.timestamp,
            message=log.message,
            service=log.service,
            level=log.level
        )
        db.add(db_log)
    db.commit()
    
    # 3. Filter incidents
    incident_logs = [log for log in parsed_logs if is_incident(log)]
    
    if not incident_logs:
         return {"message": "Logs ingested successfully. No incidents detected."}
         
    # 4. Generate Statistics
    levels = [log.level or "UNKNOWN" for log in incident_logs]
    services = [log.service or "UNKNOWN" for log in incident_logs]
    
    stats = {
        "total_incidents": len(incident_logs),
        "severity_breakdown": dict(Counter(levels)),
        "affected_services": dict(Counter(services))
    }
    
    if "FATAL" in levels or "CRITICAL" in levels:
        overall = "CRITICAL"
    elif "ERROR" in levels or "FAIL" in levels:
        overall = "ERROR"
    else:
        overall = "WARNING"
        
    # 5. Trigger background agent
    background_tasks.add_task(background_agent_task, incident_logs, stats, overall)
    
    return {
        "message": "Logs ingested successfully. Incidents detected. Agent analyzing in background.",
        "incident_count": len(incident_logs),
        "overall_severity": overall
    }

# =========================
# API ROUTES
# =========================

@app.get("/")
def home():
    return {"message": "AI Incident Management Agent Running"}

@app.get("/analyze")
def analyze_csv(background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Acts as a fallback/testing mechanism."""
    try:
        df = pd.read_csv(CSV_FILE)
        logs = []
        for _, row in df.iterrows():
            logs.append(LogEntry(timestamp=str(row["timestamp"]), message=str(row["message"])))
            
        return process_logs(logs, background_tasks, db)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process CSV: {e}")

@app.post("/analyze")
def analyze_live(batch: LogBatch, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Accepts live continuous streaming data batches."""
    return process_logs(batch.logs, background_tasks, db)

@app.get("/api/logs")
def get_logs(db: Session = Depends(get_db), limit: int = 50):
    """Endpoint for dashboard to fetch recent logs."""
    logs = db.query(DBLogEntry).order_by(DBLogEntry.created_at.desc()).limit(limit).all()
    return logs

@app.get("/api/incidents")
def get_incidents(db: Session = Depends(get_db), limit: int = 10):
    """Endpoint for dashboard to fetch completed incident analyses."""
    incidents = db.query(DBIncident).order_by(DBIncident.created_at.desc()).limit(limit).all()
    # parse the json strings back to dicts for the frontend
    result = []
    for inc in incidents:
        result.append({
            "id": inc.id,
            "overall_severity": inc.overall_severity,
            "total_incidents": inc.total_incidents,
            "affected_services": json.loads(inc.affected_services) if inc.affected_services else {},
            "severity_breakdown": json.loads(inc.severity_breakdown) if inc.severity_breakdown else {},
            "ai_analysis": inc.ai_analysis,
            "created_at": inc.created_at.isoformat() if inc.created_at else None
        })
    return result

# =========================
# RUN APPLICATION
# =========================

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
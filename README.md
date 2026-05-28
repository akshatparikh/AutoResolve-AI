<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB" />
  <img src="https://img.shields.io/badge/Ollama-Local%20LLM-black?style=for-the-badge" />
  <img src="https://img.shields.io/badge/SQLite-07405E?style=for-the-badge&logo=sqlite&logoColor=white" />
</p>

# 🛡️ AutoResolve AI — Agentic Incident Management System

**AutoResolve AI** is an agentic log analysis and incident management platform. It ingests raw, unstructured application logs, dynamically parses and classifies them using heuristic pattern matching, and triggers an autonomous AI agent that searches the web for solutions before generating a comprehensive incident report — all displayed on a real-time dashboard.

> **This is not a simple chatbot wrapper.** The system demonstrates a full agentic workflow: tool-augmented reasoning, asynchronous background processing, persistent state, and a decoupled microservice architecture.

---

## ✨ Key Features

| Feature | Description |
|---|---|
| **🤖 Agentic AI Engine** | An autonomous agent that gathers context from multiple tools (web search, historical DB) before reasoning — not just a single prompt-response. |
| **🔍 Dynamic Log Parsing** | Regex + heuristic parsing handles unstructured logs from diverse sources (tab-delimited, bracket-tagged, freeform text) without hardcoded schemas. |
| **🌐 Web Search Tool** | The agent automatically queries DuckDuckGo (targeting StackOverflow & GitHub) for real-world solutions related to the detected errors. |
| **🗄️ Persistent History Tool** | SQLAlchemy + SQLite stores all ingested logs and generated incident reports. The agent queries past incidents for pattern recognition. |
| **⚡ Async Background Processing** | FastAPI `BackgroundTasks` ensure log ingestion is non-blocking. The API responds instantly while the agent works in the background. |
| **📊 Real-Time Dashboard** | A premium React + Vite frontend with glassmorphism, dark mode, and auto-refreshing views for live log streams and AI-generated reports. |
| **🔌 Dual Ingestion Modes** | Supports both batch CSV file analysis (`GET /analyze`) and live streaming via HTTP POST (`POST /analyze`). |

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        FRONTEND (React + Vite)                  │
│  ┌──────────────┐  ┌──────────────────┐  ┌───────────────────┐  │
│  │  Stats Panel  │  │  Live Log Stream │  │  Agentic Reports  │  │
│  └──────┬───────┘  └────────┬─────────┘  └─────────┬─────────┘  │
│         │     Polls every 5s via REST API           │           │
└─────────┼───────────────────┼───────────────────────┼───────────┘
          │                   │                       │
          ▼                   ▼                       ▼
┌─────────────────────────────────────────────────────────────────┐
│                     BACKEND (FastAPI + Uvicorn)                  │
│                                                                 │
│  ┌─────────────┐    ┌──────────────────┐    ┌────────────────┐  │
│  │  POST /analyze │──▶│  Dynamic Parser  │──▶│ Incident Filter │ │
│  │  GET  /analyze │   │  (Regex+Heuristic)│  │ (Semantic)      │ │
│  └─────────────┘    └──────────────────┘    └───────┬────────┘  │
│                                                     │           │
│                              ┌───────────────────────┘          │
│                              ▼                                  │
│                    ┌──────────────────┐                          │
│                    │  BackgroundTask  │                          │
│                    │  (Non-Blocking)  │                          │
│                    └────────┬─────────┘                          │
│                             │                                   │
│                    ┌────────▼─────────┐                          │
│                    │   AGENT ENGINE   │                          │
│                    │                  │                          │
│                    │  ┌────────────┐  │                          │
│                    │  │ Tool 1:    │  │                          │
│                    │  │ Web Search │  │  ◀── DuckDuckGo API      │
│                    │  └────────────┘  │                          │
│                    │  ┌────────────┐  │                          │
│                    │  │ Tool 2:    │  │                          │
│                    │  │ DB History │  │  ◀── SQLite              │
│                    │  └────────────┘  │                          │
│                    │  ┌────────────┐  │                          │
│                    │  │ Reasoning: │  │                          │
│                    │  │ Local LLM  │  │  ◀── Ollama (phi3/llama3)│
│                    │  └────────────┘  │                          │
│                    └────────┬─────────┘                          │
│                             │                                   │
│                    ┌────────▼─────────┐                          │
│                    │   SQLite DB      │                          │
│                    │  (incidents.db)  │                          │
│                    └──────────────────┘                          │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
AI-Incident_analyzer/
├── app/
│   ├── main.py          # FastAPI app, routes, log processing pipeline
│   ├── agent.py         # Agentic AI engine with tool-calling (web search, DB history)
│   ├── database.py      # SQLAlchemy engine & session configuration
│   ├── models.py        # Database schemas (DBLogEntry, DBIncident)
│   └── test_app.py      # Test script for POST /analyze endpoint
├── frontend/
│   └── src/
│       ├── App.jsx      # React dashboard (stats, log stream, incident reports)
│       ├── index.css    # Premium dark-mode glassmorphic CSS
│       └── main.jsx     # React entry point
├── post_csv.py          # Utility script to ingest CSV logs via POST
├── shortlog.csv         # Sample production log data
├── log.csv              # Extended production log dataset
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.10+**
- **Node.js 18+**
- **Ollama** — Install from [ollama.com](https://ollama.com)

### 1. Clone the Repository

```bash
git clone https://github.com/akshatparikh/AutoResolve-AI.git
cd AutoResolve-AI
```

### 2. Set Up the Backend

```bash
# Create and activate virtual environment
python -m venv .venv

# Windows
.\.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

# Install dependencies
pip install fastapi uvicorn pandas sqlalchemy duckduckgo-search ollama pydantic requests
```

### 3. Pull a Local LLM via Ollama

```bash
# Recommended: Llama 3 (8B) for best results
ollama pull llama3

# Alternative: Phi-3 (3.8B) — lighter but may hallucinate on complex prompts
ollama pull phi3
```

> **Note:** Update the `model` parameter in `app/agent.py` (line 63) to match the model you pulled.

### 4. Start the Backend Server

```bash
# From the project root directory
uvicorn app.main:app --port 8000 --reload
```

### 5. Set Up & Start the Frontend

```bash
cd frontend
npm install
npm run dev
```

### 6. Open the Dashboard

Navigate to **http://localhost:5173** in your browser.

### 7. Ingest Logs & Trigger the Agent

```bash
# From the project root directory
python post_csv.py
```

This reads `shortlog.csv`, sends all logs to the backend via `POST /analyze`, and triggers the agentic background analysis. Watch the dashboard update in real time!

---

## 🔌 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Health check |
| `GET` | `/analyze` | Ingest logs from local `shortlog.csv` and trigger analysis |
| `POST` | `/analyze` | Accept a JSON batch of logs for live streaming ingestion |
| `GET` | `/api/logs?limit=50` | Fetch recent parsed logs from the database |
| `GET` | `/api/incidents?limit=10` | Fetch completed AI incident reports from the database |

### POST /analyze — Request Body

```json
{
  "logs": [
    {
      "timestamp": "2026-05-13T18:08:37.531Z",
      "message": "System.AggregateException: One or more errors occurred."
    },
    {
      "timestamp": "2026-05-13T18:06:39",
      "message": "[TASK_MANAGER    ]E:  Stream component failed at subtask 0"
    }
  ]
}
```

---

## 🧠 How the Agentic Workflow Works

Traditional AI integrations send a prompt and get a response. **AutoResolve AI** implements a true agentic pattern:

1. **Ingest** — Raw logs arrive via POST or CSV.
2. **Parse** — Dynamic regex + heuristic parsers extract metadata (service, severity) from unstructured text.
3. **Filter** — Semantic anomaly detection identifies which logs represent actual incidents.
4. **Store** — All logs are persisted to SQLite for historical context and dashboard display.
5. **Dispatch** — Incidents are handed off to an async background task (non-blocking).
6. **Agent: Tool 1 — Web Search** — The agent queries DuckDuckGo for StackOverflow/GitHub solutions matching the error signature.
7. **Agent: Tool 2 — History Lookup** — The agent queries the SQLite database for the 5 most recent past incidents to detect recurring patterns.
8. **Agent: Reasoning** — The local LLM (via Ollama) receives the logs + web context + historical context and generates a structured Markdown incident report.
9. **Persist** — The completed report is saved to the database.
10. **Display** — The React dashboard auto-polls and renders the report with severity badges and formatted Markdown.

---

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Backend Framework** | FastAPI | Async REST API with background tasks |
| **AI Inference** | Ollama (phi3 / llama3) | Local LLM — zero data leaves your machine |
| **Agent Tools** | DuckDuckGo Search | Web search for real-world error solutions |
| **Database** | SQLAlchemy + SQLite | Persistent log and incident storage |
| **Frontend** | React + Vite | Real-time dashboard with hot-reloading |
| **Styling** | Vanilla CSS (Glassmorphism) | Premium dark-mode UI with micro-animations |
| **Data Validation** | Pydantic | Strict request/response schemas |

---

## 🔮 Future Enhancements

- **Known Solutions / Runbook Cache** — Store approved solutions in the DB so the system can instantly resolve repeated errors without invoking the LLM.
- **Alerting & Notifications** — Slack/email/PagerDuty integration when critical incidents are detected.
- **Vector Embeddings for Semantic Search** — Use embeddings to find similar past incidents instead of keyword matching.

---

<p align="center">
  Built with ☕ and a passion for intelligent automation.
</p>

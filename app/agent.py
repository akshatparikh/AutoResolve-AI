from ollama import chat
from duckduckgo_search import DDGS
from sqlalchemy.orm import Session
from app.models import DBIncident
import json

def search_web_for_solution(error_query: str) -> str:
    """Uses DuckDuckGo to search for common solutions to the error."""
    try:
        results = DDGS().text(f"{error_query} site:stackoverflow.com OR site:github.com", max_results=3)
        context = ""
        for i, r in enumerate(results):
            context += f"Result {i+1}:\nTitle: {r['title']}\nSnippet: {r['body']}\n\n"
        return context if context else "No web solutions found."
    except Exception as e:
        return f"Web search failed: {e}"

def search_history_for_similar_incidents(db: Session, keywords: list) -> str:
    """Searches the database for recent incidents that might be related."""
    try:
        # Simple history lookup by scanning the AI analysis of past incidents
        recent_incidents = db.query(DBIncident).order_by(DBIncident.created_at.desc()).limit(5).all()
        history_context = ""
        for inc in recent_incidents:
            history_context += f"Past Incident (Severity: {inc.overall_severity}):\n{inc.ai_analysis[:200]}...\n\n"
        return history_context if history_context else "No historical incidents found."
    except Exception as e:
        return f"History search failed: {e}"

def agentic_analyze(db: Session, log_text: str, main_error_keyword: str) -> str:
    """Agentic workflow: gather context before generating analysis."""
    
    print(f"Agent: Searching web for solutions related to '{main_error_keyword}'...")
    web_context = search_web_for_solution(main_error_keyword)
    
    print("Agent: Checking history for similar incidents...")
    history_context = search_history_for_similar_incidents(db, [main_error_keyword])
    
    prompt = f"""
You are an advanced AI Incident Response Agent. Your sole purpose is to analyze the text provided below. 

Do NOT attempt to browse the internet or access external databases. All the information you need has already been gathered and is provided to you in the sections below.

### Production Logs to Analyze
{log_text}

### Pre-Gathered Web Search Results (StackOverflow/GitHub context)
{web_context}

### Pre-Gathered Historical Incidents
{history_context}

Provide a detailed report in Markdown format with the following sections:
1. **Incident Summary**: What is happening right now?
2. **Discovered Error Types**: Group the logs into specific error categories.
3. **Probable Root Causes**: Why is this happening based on the logs and web context?
4. **Impacted Services**: Which services are affected?
5. **Overall Severity Level**: (CRITICAL, ERROR, WARNING, etc.)
6. **Recommended Actions**: What should the developer do to fix this based on the provided web search context? Provide code snippets if possible.
"""
    try:
        response = chat(
            model="llama3.1:8b",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )
        return response["message"]["content"]
    except Exception as e:
        return f"Agent Analysis failed. Make sure Ollama and the phi3 model are running. Error: {e}"

from __future__ import annotations

import json
import os
import re
from typing import Any

from app.schemas import LogEntry
from app.repo_context import RepoContextProvider
from app.analyzers.feature_extractor import extract_features
from app.analyzers.classifier import classify_features, determine_severity
from app.playbooks.registry import get_playbooks_for_categories


def safe_parse_json_response(content: str) -> dict[str, Any]:
    try:
        return json.loads(content)
    except Exception:
        pass

    match = re.search(r"\{.*\}", content, flags=re.DOTALL)

    if match:
        try:
            return json.loads(match.group(0))
        except Exception:
            pass

    return {
        "incident_summary": content,
        "overall_severity": "UNKNOWN",
        "confidence": 0.3,
        "needs_human_review": True,
    }


def build_confirmed_facts(features: dict[str, Any]) -> list[str]:
    facts = []

    if features.get("exception_types"):
        facts.append(f"Exception types detected: {features['exception_types']}")

    if features.get("application_stack_frames"):
        top = features["application_stack_frames"][0]
        facts.append(
            f"Top application stack frame appears to be {top.get('file')} line {top.get('line')} in {top.get('function')}."
        )

    entities = features.get("entities", {})

    if entities.get("missing_keys"):
        facts.append(f"Missing key/field indicators detected: {entities['missing_keys']}")

    if entities.get("env_vars"):
        facts.append(f"Environment variable references detected: {entities['env_vars']}")

    if entities.get("http_statuses"):
        facts.append(f"HTTP error statuses detected: {entities['http_statuses']}")

    if entities.get("dependency_hosts"):
        facts.append(f"Dependency hosts detected: {entities['dependency_hosts']}")

    if features.get("raw_log_count"):
        facts.append(f"Analyzed {features['raw_log_count']} log entries.")

    return facts


def build_primary_failure_points(features: dict[str, Any], repo_context: list[dict[str, Any]]) -> list[dict[str, Any]]:
    points = []

    frames = features.get("application_stack_frames") or features.get("stack_frames") or []

    for frame in frames[:3]:
        points.append({
            "file": frame.get("file"),
            "line": frame.get("line"),
            "function": frame.get("function"),
            "language": frame.get("language"),
            "evidence": frame.get("raw"),
        })

    # Add source snippet references.
    for context in repo_context:
        if context.get("type") == "stack_frame_context":
            snippet = context.get("context", {})
            points.append({
                "file": snippet.get("relative_file") or snippet.get("file"),
                "line": snippet.get("requested_line"),
                "function": context.get("frame", {}).get("function"),
                "language": context.get("frame", {}).get("language"),
                "evidence": "Repository snippet was found for this stack frame.",
            })

    # Dedupe
    seen = set()
    deduped = []

    for point in points:
        key = (point.get("file"), point.get("line"), point.get("function"))
        if key in seen:
            continue
        seen.add(key)
        deduped.append(point)

    return deduped[:5]


def build_suspected_root_causes(
    classifications: list[dict[str, Any]],
    features: dict[str, Any],
    repo_context: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    causes = []
    entities = features.get("entities", {})

    for classification in classifications[:4]:
        category = classification["category"]

        if category == "DATA_SCHEMA":
            evidence = []

            if entities.get("missing_keys"):
                evidence.append(f"Missing keys/fields: {entities['missing_keys']}")

            if entities.get("invalid_placeholders"):
                evidence.append(f"Invalid expression placeholders: {entities['invalid_placeholders']}")

            causes.append({
                "cause": "Input payload or data shape does not match what the application expects.",
                "category": category,
                "confidence": classification["confidence"],
                "evidence": evidence or classification["evidence"],
                "reasoning": "The logs contain missing-key, required-field, invalid-key, or schema-related indicators.",
            })

        elif category == "TIMEOUT":
            causes.append({
                "cause": "A dependency or internal operation exceeded its timeout.",
                "category": category,
                "confidence": classification["confidence"],
                "evidence": classification["evidence"],
                "reasoning": "Timeout terms were found in logs. The exact dependency should be confirmed from traces or source context.",
            })

        elif category == "PERMISSION":
            causes.append({
                "cause": "The runtime identity or credential likely lacks required permissions.",
                "category": category,
                "confidence": classification["confidence"],
                "evidence": classification["evidence"],
                "reasoning": "Permission or authorization indicators were found in logs.",
            })

        elif category == "RESOURCE_EXHAUSTION":
            causes.append({
                "cause": "The service may be exhausting memory, disk, file handles, or connection pools.",
                "category": category,
                "confidence": classification["confidence"],
                "evidence": classification["evidence"],
                "reasoning": "Resource exhaustion indicators were found in logs.",
            })

        elif category == "DEPENDENCY_FAILURE":
            causes.append({
                "cause": "A downstream service or network dependency is failing.",
                "category": category,
                "confidence": classification["confidence"],
                "evidence": classification["evidence"],
                "reasoning": "Dependency failure signals such as connection errors or HTTP 5xx statuses were found.",
            })

        elif category == "CONFIGURATION":
            causes.append({
                "cause": "Required runtime configuration may be missing or invalid.",
                "category": category,
                "confidence": classification["confidence"],
                "evidence": classification["evidence"],
                "reasoning": "Configuration-related errors or missing environment variables were found.",
            })

        elif category == "APPLICATION_EXCEPTION":
            causes.append({
                "cause": "Unhandled application exception occurred in the application code path.",
                "category": category,
                "confidence": classification["confidence"],
                "evidence": classification["evidence"],
                "reasoning": "A stack trace or exception type was found. Inspect the top application-owned stack frame.",
            })

    return causes


def build_recommended_actions(
    classifications: list[dict[str, Any]],
    playbooks: dict[str, Any],
) -> list[dict[str, Any]]:
    actions = []

    for classification in classifications:
        category = classification["category"]
        playbook = playbooks.get(category)

        if not playbook:
            continue

        for action in playbook.get("recommended_actions", []):
            enriched = dict(action)
            enriched["category"] = category
            enriched["classification_confidence"] = classification["confidence"]
            actions.append(enriched)

    return actions[:10]


def build_error_categories(features: dict[str, Any]) -> list[dict[str, Any]]:
    result = []

    for group in features.get("error_groups", [])[:8]:
        result.append({
            "category": group["normalized_message"][:140],
            "count_estimate": group["count"],
            "levels": group["levels"],
            "services": group["services"],
            "example_logs": group["examples"],
        })

    return result


def build_impacted_services(features: dict[str, Any]) -> list[dict[str, Any]]:
    services = []

    for service, count in features.get("services", {}).items():
        services.append({
            "service": service,
            "impact": f"{count} log entries are associated with this service.",
            "evidence": f"Service appeared in parsed logs {count} time(s).",
        })

    return services


def deterministic_report(
    logs: list[LogEntry],
    repo_path: str,
) -> dict[str, Any]:
    features = extract_features(logs)
    classifications = classify_features(features)
    severity = determine_severity(features, classifications)

    categories = [item["category"] for item in classifications]
    playbooks = get_playbooks_for_categories(categories)

    repo_provider = RepoContextProvider(repo_path)
    repo_context = repo_provider.build_context(features)

    confirmed_facts = build_confirmed_facts(features)
    primary_failure_points = build_primary_failure_points(features, repo_context)
    suspected_root_causes = build_suspected_root_causes(classifications, features, repo_context)
    recommended_actions = build_recommended_actions(classifications, playbooks)

    if classifications:
        top_category = classifications[0]["category"]
        summary = f"Detected a likely {top_category} incident with severity {severity}."
        confidence = classifications[0]["confidence"]
    else:
        summary = "No strong incident class was detected. More logs or context may be required."
        confidence = 0.35

    report = {
        "incident_summary": summary,
        "overall_severity": severity,
        "confidence": confidence,
        "incident_classes": classifications,
        "confirmed_facts": confirmed_facts,
        "suspected_root_causes": suspected_root_causes,
        "primary_failure_points": primary_failure_points,
        "error_categories": build_error_categories(features),
        "impacted_services": build_impacted_services(features),
        "recommended_actions": recommended_actions,
        "repo_context_used": repo_context,
        "features": features,
        "needs_human_review": True,
    }

    return report


def build_llm_prompt(deterministic: dict[str, Any]) -> str:
    compact = {
        "incident_summary": deterministic.get("incident_summary"),
        "overall_severity": deterministic.get("overall_severity"),
        "incident_classes": deterministic.get("incident_classes"),
        "confirmed_facts": deterministic.get("confirmed_facts"),
        "suspected_root_causes": deterministic.get("suspected_root_causes"),
        "primary_failure_points": deterministic.get("primary_failure_points"),
        "recommended_actions": deterministic.get("recommended_actions"),
        "repo_context_used": deterministic.get("repo_context_used"),
        "features": {
            "exception_types": deterministic.get("features", {}).get("exception_types"),
            "entities": deterministic.get("features", {}).get("entities"),
            "application_stack_frames": deterministic.get("features", {}).get("application_stack_frames"),
            "error_groups": deterministic.get("features", {}).get("error_groups", [])[:5],
        },
    }

    return f"""
You are an expert incident response analyst.

You are given:
- Extracted log features
- Incident classifications
- Playbooks
- Source-code snippets from the repository

Rules:
- Do not invent files, services, metrics, or causes.
- Separate confirmed facts from hypotheses.
- Every root cause must include evidence.
- Do not suggest automatic production changes unless the fix is clearly safe.
- Prefer human-reviewed code changes.
- Return valid JSON only.
- Keep the same top-level JSON structure as the input where possible.

Deterministic Analysis:
{json.dumps(compact, indent=2)}

Return a refined incident report JSON with:
- incident_summary
- overall_severity
- confidence
- incident_classes
- confirmed_facts
- suspected_root_causes
- primary_failure_points
- error_categories
- impacted_services
- recommended_actions
- repo_context_used
- needs_human_review
"""


def refine_with_llm(deterministic: dict[str, Any]) -> dict[str, Any]:
    model = os.getenv("OLLAMA_MODEL", "phi3:latest")

    print(f"[LLM] refine_with_llm called, model={model}")

    try:
        from ollama import chat
        print("[LLM] ollama package imported successfully")
    except Exception as import_err:
        print(f"[LLM] FAILED to import ollama: {import_err}")
        deterministic["developer_note"] = "Ollama package is not available. Returning deterministic report."
        return deterministic

    prompt = build_llm_prompt(deterministic)

    try:
        print(f"[LLM] Sending request to Ollama ({model})... this may take a while")
        response = chat(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "You produce precise evidence-based JSON incident reports.",
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            options={
                "temperature": 0.1,
                "top_p": 0.9,
                "num_ctx": 8192,
            },
        )

        content = response["message"]["content"]
        print(f"[LLM] Got response from Ollama ({len(content)} chars)")
        refined = safe_parse_json_response(content)

        # Preserve features because the LLM does not need to return all raw details.
        refined.setdefault("features", deterministic.get("features", {}))
        refined.setdefault("repo_context_used", deterministic.get("repo_context_used", []))
        refined.setdefault("needs_human_review", True)
        refined["llm_used"] = True
        refined["llm_model"] = model

        return refined

    except Exception as e:
        print(f"[LLM] FAILED during Ollama call: {type(e).__name__}: {e}")
        deterministic["developer_note"] = f"LLM refinement failed: {e}"
        return deterministic


def analyze_incident(
    logs: list[LogEntry],
    repo_path: str,
    use_llm: bool = False,
) -> dict[str, Any]:
    deterministic = deterministic_report(logs=logs, repo_path=repo_path)

    if not use_llm:
        return deterministic

    return refine_with_llm(deterministic)
from __future__ import annotations

from typing import Any


CATEGORY_DEFINITIONS = {
    "DATA_SCHEMA": {
        "description": "Input data, schema, payload, dictionary key, or field mismatch.",
        "feature_flags": ["contains_data_schema_error"],
        "entity_boosts": ["missing_keys", "invalid_placeholders"],
    },
    "TIMEOUT": {
        "description": "Operation exceeded timeout/deadline or took too long.",
        "feature_flags": ["contains_timeout"],
        "entity_boosts": [],
    },
    "PERMISSION": {
        "description": "Authentication, authorization, IAM, token, or permission issue.",
        "feature_flags": ["contains_permission_error"],
        "entity_boosts": [],
    },
    "RESOURCE_EXHAUSTION": {
        "description": "Memory, disk, file handles, connection pool, or capacity exhaustion.",
        "feature_flags": ["contains_resource_error"],
        "entity_boosts": [],
    },
    "DEPENDENCY_FAILURE": {
        "description": "External service, database, network, or API dependency failure.",
        "feature_flags": ["contains_dependency_error"],
        "entity_boosts": ["dependency_hosts", "http_statuses"],
    },
    "CONFIGURATION": {
        "description": "Missing or invalid configuration, environment variable, or secret.",
        "feature_flags": ["contains_config_error"],
        "entity_boosts": ["env_vars"],
    },
    "APPLICATION_EXCEPTION": {
        "description": "Unhandled application exception detected from stack trace.",
        "feature_flags": ["contains_traceback"],
        "entity_boosts": ["exception_types"],
    },
}


def classify_features(features: dict[str, Any]) -> list[dict[str, Any]]:
    classifications = []

    entities = features.get("entities", {})

    for category, definition in CATEGORY_DEFINITIONS.items():
        score = 0
        evidence = []

        for flag in definition["feature_flags"]:
            if features.get(flag):
                score += 2
                evidence.append(f"Feature flag matched: {flag}")

        for entity_key in definition["entity_boosts"]:
            values = entities.get(entity_key, [])
            if values:
                score += min(len(values), 3)
                evidence.append(f"Entities found for {entity_key}: {values[:5]}")

        if category == "APPLICATION_EXCEPTION" and features.get("exception_types"):
            score += 2
            evidence.append(f"Exception types found: {features.get('exception_types')}")

        if score > 0:
            confidence = min(0.95, 0.35 + (score * 0.12))
            classifications.append({
                "category": category,
                "description": definition["description"],
                "score": score,
                "confidence": round(confidence, 2),
                "evidence": evidence,
            })

    classifications.sort(key=lambda item: item["score"], reverse=True)

    return classifications


def determine_severity(features: dict[str, Any], classifications: list[dict[str, Any]]) -> str:
    levels = {key.upper(): value for key, value in features.get("levels", {}).items()}
    categories = {item["category"] for item in classifications}

    if "CRITICAL" in levels or "FATAL" in levels:
        return "CRITICAL"

    if "RESOURCE_EXHAUSTION" in categories:
        return "CRITICAL"

    if "PERMISSION" in categories and "DEPENDENCY_FAILURE" in categories:
        return "CRITICAL"

    if levels.get("ERROR", 0) >= 10:
        return "CRITICAL"

    if "ERROR" in levels:
        return "ERROR"

    if categories:
        return "ERROR"

    if "WARNING" in levels:
        return "WARNING"

    return "UNKNOWN"
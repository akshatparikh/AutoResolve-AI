from __future__ import annotations

import re
from collections import Counter
from typing import Any

from app.schemas import LogEntry


def normalize_level(level: str | None) -> str:
    if not level:
        return "UNKNOWN"

    value = level.strip().upper()

    mapping = {
        "ERR": "ERROR",
        "FAIL": "ERROR",
        "FAILED": "ERROR",
        "FATAL": "FATAL",
        "CRITICAL": "CRITICAL",
        "WARN": "WARNING",
        "WARNING": "WARNING",
        "INFO": "INFO",
        "INFORMATION": "INFO",
        "DEBUG": "DEBUG",
        "TRACE": "TRACE",
    }

    return mapping.get(value, value)


def normalize_message(message: str) -> str:
    msg = message.lower()

    # UUIDs
    msg = re.sub(
        r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b",
        "<uuid>",
        msg,
        flags=re.IGNORECASE,
    )

    # ISO timestamps
    msg = re.sub(
        r"\d{4}-\d{2}-\d{2}t\d{2}:\d{2}:\d{2}(?:\.\d+)?z?",
        "<timestamp>",
        msg,
        flags=re.IGNORECASE,
    )

    # File line numbers
    msg = re.sub(r":line\s+\d+", ":line <num>", msg, flags=re.IGNORECASE)
    msg = re.sub(r", line \d+", ", line <num>", msg, flags=re.IGNORECASE)

    # IP addresses
    msg = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "<ip>", msg)

    # Standalone numbers
    msg = re.sub(r"\b\d+\b", "<num>", msg)

    # Whitespace
    msg = re.sub(r"\s+", " ", msg)

    return msg.strip()


def extract_python_stack_frames(text: str) -> list[dict[str, Any]]:
    frames = []

    pattern = r'File "([^"]+)", line (\d+), in ([A-Za-z0-9_<>]+)'

    for match in re.finditer(pattern, text):
        frames.append({
            "file": match.group(1),
            "line": int(match.group(2)),
            "function": match.group(3),
            "language": "python",
            "raw": match.group(0),
        })

    return frames


def extract_dotnet_stack_frames(text: str) -> list[dict[str, Any]]:
    frames = []

    pattern = (
        r"at\s+"
        r"(?P<method>[A-Za-z0-9_.<>`]+\(.*?\))"
        r"\s+in\s+"
        r"(?P<file>.*?):line\s+"
        r"(?P<line>\d+)"
    )

    for match in re.finditer(pattern, text, flags=re.DOTALL):
        frames.append({
            "file": match.group("file").strip(),
            "line": int(match.group("line")),
            "function": match.group("method").strip(),
            "language": "dotnet",
            "raw": match.group(0),
        })

    return frames


def extract_javascript_stack_frames(text: str) -> list[dict[str, Any]]:
    frames = []

    pattern = r"at\s+(?:(?P<func>[A-Za-z0-9_.$<>]+)\s+)?\(?((?P<file>[^():]+):(?P<line>\d+):(?P<col>\d+))\)?"

    for match in re.finditer(pattern, text):
        file_name = match.group("file")

        if not file_name:
            continue

        frames.append({
            "file": file_name,
            "line": int(match.group("line")),
            "function": match.group("func"),
            "language": "javascript",
            "raw": match.group(0),
        })

    return frames


def extract_exception_types(text: str) -> list[str]:
    patterns = [
        r"\b[A-Za-z_][A-Za-z0-9_]*Error\b",
        r"\b[A-Za-z_][A-Za-z0-9_]*Exception\b",
        r"\bSystem\.[A-Za-z0-9_.]+Exception\b",
        r"\b[A-Za-z0-9_.]+Exception\b",
    ]

    found = []

    for pattern in patterns:
        found.extend(re.findall(pattern, text))

    return list(dict.fromkeys(found))


def extract_entities(text: str) -> dict[str, list[str]]:
    entities: dict[str, list[str]] = {
        "missing_keys": [],
        "env_vars": [],
        "table_names": [],
        "http_statuses": [],
        "invalid_placeholders": [],
        "exception_types": [],
        "dependency_hosts": [],
    }

    # Python KeyError: 'customer_id'
    for match in re.finditer(r"KeyError:\s*['\"]([^'\"]+)['\"]", text):
        entities["missing_keys"].append(match.group(1))

    # Generic missing key messages
    for match in re.finditer(
        r"(?:missing|required|not present).*?(?:key|field|attribute).*?['\"]([A-Za-z0-9_ .-]+)['\"]",
        text,
        flags=re.IGNORECASE,
    ):
        entities["missing_keys"].append(match.group(1).strip())

    # .NET dictionary key pattern
    for match in re.finditer(
        r"The given key ['\"]([^'\"]+)['\"] was not present in the dictionary",
        text,
        flags=re.IGNORECASE,
    ):
        entities["missing_keys"].append(match.group(1).strip())

    # Environment variables
    for match in re.finditer(
        r"(?:environment variable|env var|ENV)\s+['\"]?([A-Z][A-Z0-9_]+)['\"]?",
        text,
        flags=re.IGNORECASE,
    ):
        entities["env_vars"].append(match.group(1))

    # Table names, basic pattern
    for match in re.finditer(r"\b([A-Z0-9_]*TABLE[A-Z0-9_]*|[A-Z0-9_]+_LOG)\b", text):
        entities["table_names"].append(match.group(1))

    # HTTP statuses
    for match in re.finditer(r"\bHTTP\s*([45]\d\d)\b|\bstatus(?: code)?[=: ]+([45]\d\d)\b", text, flags=re.IGNORECASE):
        status = match.group(1) or match.group(2)
        entities["http_statuses"].append(status)

    # DynamoDB-style invalid placeholders
    for match in re.finditer(r"key:\s*['\"]([^'\"]+)['\"]", text, flags=re.IGNORECASE):
        value = match.group(1)
        if value.startswith(":") or value.startswith("#"):
            entities["invalid_placeholders"].append(value)

    # URLs/hosts
    for match in re.finditer(r"https?://([^/\s]+)", text, flags=re.IGNORECASE):
        entities["dependency_hosts"].append(match.group(1))

    entities["exception_types"] = extract_exception_types(text)

    # Dedupe
    for key, values in entities.items():
        entities[key] = list(dict.fromkeys(values))

    return entities


def summarize_error_groups(logs: list[LogEntry]) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, Any]] = {}

    for log in logs:
        normalized = normalize_message(log.message)

        if normalized not in grouped:
            grouped[normalized] = {
                "normalized_message": normalized,
                "count": 0,
                "levels": Counter(),
                "services": Counter(),
                "examples": [],
            }

        grouped[normalized]["count"] += 1
        grouped[normalized]["levels"][normalize_level(log.level)] += 1
        grouped[normalized]["services"][log.service or "UNKNOWN"] += 1

        if len(grouped[normalized]["examples"]) < 3:
            grouped[normalized]["examples"].append(log.model_dump())

    result = []

    for group in grouped.values():
        result.append({
            "normalized_message": group["normalized_message"],
            "count": group["count"],
            "levels": dict(group["levels"]),
            "services": dict(group["services"]),
            "examples": group["examples"],
        })

    return sorted(result, key=lambda item: item["count"], reverse=True)


def extract_features(logs: list[LogEntry]) -> dict[str, Any]:
    joined_text = "\n".join(log.message for log in logs)

    levels = Counter(normalize_level(log.level) for log in logs)
    services = Counter(log.service or "UNKNOWN" for log in logs)

    stack_frames = []
    stack_frames.extend(extract_python_stack_frames(joined_text))
    stack_frames.extend(extract_dotnet_stack_frames(joined_text))
    stack_frames.extend(extract_javascript_stack_frames(joined_text))

    # Prefer application frames over obvious framework frames.
    framework_markers = [
        "site-packages",
        "dist-packages",
        "node_modules",
        "Microsoft.",
        "System.",
        "Amazon.Lambda.RuntimeSupport",
    ]

    application_frames = [
        frame for frame in stack_frames
        if not any(marker in frame.get("file", "") or marker in frame.get("function", "") for marker in framework_markers)
    ]

    entities = extract_entities(joined_text)

    features = {
        "raw_log_count": len(logs),
        "levels": dict(levels),
        "services": dict(services),
        "error_groups": summarize_error_groups(logs),
        "exception_types": entities.get("exception_types", []),
        "stack_frames": stack_frames,
        "application_stack_frames": application_frames,
        "entities": entities,
        "contains_traceback": "Traceback" in joined_text,
        "contains_timeout": bool(re.search(r"\btimeout|timed out|deadline exceeded\b", joined_text, flags=re.IGNORECASE)),
        "contains_permission_error": bool(re.search(r"\bpermission denied|access denied|unauthorized|forbidden|401|403\b", joined_text, flags=re.IGNORECASE)),
        "contains_resource_error": bool(re.search(r"\bout of memory|memoryerror|disk full|too many open files|connection pool exhausted\b", joined_text, flags=re.IGNORECASE)),
        "contains_dependency_error": bool(re.search(r"\bconnection refused|econnrefused|503|502|504|service unavailable|bad gateway\b", joined_text, flags=re.IGNORECASE)),
        "contains_config_error": bool(re.search(r"\bmissing environment variable|invalid configuration|config error|secret not found\b", joined_text, flags=re.IGNORECASE)),
        "contains_data_schema_error": bool(re.search(r"\bkeyerror|missing key|missing field|required field|not present in the dictionary|invalid key|schema\b", joined_text, flags=re.IGNORECASE)),
        "joined_text_preview": joined_text[:5000],
    }

    return features
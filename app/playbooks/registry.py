from __future__ import annotations

from typing import Any


PLAYBOOKS: dict[str, dict[str, Any]] = {
    "DATA_SCHEMA": {
        "summary": "Input data does not match what the application expects.",
        "recommended_actions": [
            {
                "priority": "P1",
                "action": "Validate required fields before processing.",
                "why": "Missing or malformed fields should be handled before business logic runs.",
                "commands_or_code": "Use safe access patterns such as dict.get(), TryGetValue(), schema validators, or typed DTO validation.",
            },
            {
                "priority": "P1",
                "action": "Send malformed messages to a dead-letter queue or quarantine path.",
                "why": "A single bad event should not repeatedly crash the processor.",
                "commands_or_code": "Add a DLQ path with sanitized payload metadata and correlation ID.",
            },
            {
                "priority": "P2",
                "action": "Standardize field names between producers and consumers.",
                "why": "Field name drift is a common cause of missing-key failures.",
                "commands_or_code": "Add contract tests between producer and consumer.",
            },
        ],
    },
    "TIMEOUT": {
        "summary": "An operation exceeded its expected deadline.",
        "recommended_actions": [
            {
                "priority": "P1",
                "action": "Identify which dependency or operation timed out.",
                "why": "Increasing timeout blindly can hide the real bottleneck.",
                "commands_or_code": "Check traces, dependency latency metrics, and retry counts.",
            },
            {
                "priority": "P1",
                "action": "Add bounded retries with exponential backoff if the operation is safe to retry.",
                "why": "Transient network/dependency issues should be retried safely.",
                "commands_or_code": "Use jittered exponential backoff and a max retry budget.",
            },
            {
                "priority": "P2",
                "action": "Review connection pool limits and downstream service health.",
                "why": "Timeouts are often caused by saturation rather than code failure.",
                "commands_or_code": "Inspect pool utilization, queue depth, CPU, and memory.",
            },
        ],
    },
    "PERMISSION": {
        "summary": "The application lacks required access or credentials.",
        "recommended_actions": [
            {
                "priority": "P1",
                "action": "Verify runtime identity permissions.",
                "why": "Access errors often occur after IAM, service account, or secret changes.",
                "commands_or_code": "Compare current permissions against the last known working deployment.",
            },
            {
                "priority": "P1",
                "action": "Check whether secrets or tokens were rotated.",
                "why": "Expired or missing credentials can produce authorization failures.",
                "commands_or_code": "Verify secret version, mount path, and environment variable names.",
            },
            {
                "priority": "P2",
                "action": "Apply least-privilege permission changes only after confirming the missing permission.",
                "why": "Avoid broad permissions during incident response.",
                "commands_or_code": "Add only the specific action/resource required.",
            },
        ],
    },
    "RESOURCE_EXHAUSTION": {
        "summary": "The service may be exhausting memory, disk, file handles, or connection pools.",
        "recommended_actions": [
            {
                "priority": "P0",
                "action": "Stabilize the service by reducing load, scaling, or restarting unhealthy instances.",
                "why": "Resource exhaustion can cause cascading failures.",
                "commands_or_code": "Check memory, CPU, disk, open files, and connection pool metrics.",
            },
            {
                "priority": "P1",
                "action": "Look for leaks or unbounded collections.",
                "why": "Out-of-memory and too-many-open-files errors often indicate leaks.",
                "commands_or_code": "Review recent code changes and heap/file-handle metrics.",
            },
        ],
    },
    "DEPENDENCY_FAILURE": {
        "summary": "A downstream dependency or network call is failing.",
        "recommended_actions": [
            {
                "priority": "P1",
                "action": "Check downstream dependency health and recent incidents.",
                "why": "The application may be healthy while a dependency is unavailable.",
                "commands_or_code": "Check status pages, health checks, dashboards, and error rates.",
            },
            {
                "priority": "P1",
                "action": "Add or verify circuit breakers and fallback behavior.",
                "why": "Dependency failures should not cascade through the system.",
                "commands_or_code": "Use circuit breaker thresholds and bounded retries.",
            },
        ],
    },
    "CONFIGURATION": {
        "summary": "The application appears to have missing or invalid configuration.",
        "recommended_actions": [
            {
                "priority": "P1",
                "action": "Verify required environment variables and secrets are present.",
                "why": "Missing config often breaks services immediately after deployment.",
                "commands_or_code": "Compare deployment config against staging/previous release.",
            },
            {
                "priority": "P2",
                "action": "Fail fast at startup for missing required config.",
                "why": "Startup validation is safer than runtime surprises.",
                "commands_or_code": "Add explicit config validation with clear error messages.",
            },
        ],
    },
    "APPLICATION_EXCEPTION": {
        "summary": "An unhandled application exception occurred.",
        "recommended_actions": [
            {
                "priority": "P1",
                "action": "Inspect the first application-owned stack frame.",
                "why": "The top application frame is usually more actionable than framework/runtime frames.",
                "commands_or_code": "Review the source snippet around the reported file and line.",
            },
            {
                "priority": "P2",
                "action": "Add regression tests for the failing input or execution path.",
                "why": "Tests prevent the same incident from recurring.",
                "commands_or_code": "Create tests for null, missing, malformed, and boundary inputs.",
            },
        ],
    },
}


def get_playbooks_for_categories(categories: list[str]) -> dict[str, dict[str, Any]]:
    return {
        category: PLAYBOOKS[category]
        for category in categories
        if category in PLAYBOOKS
    }
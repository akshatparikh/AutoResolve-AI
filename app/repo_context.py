from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any


SUPPORTED_EXTENSIONS = {
    ".py",
    ".cs",
    ".js",
    ".ts",
    ".java",
    ".go",
    ".rb",
    ".php",
    ".yaml",
    ".yml",
    ".json",
    ".toml",
    ".ini",
    ".env",
}


class RepoContextProvider:
    """
    Reads source-code context from a local repository.

    This is intentionally read-only. It does not edit files.

    Responsibilities:
    - Resolve stack-trace file paths to files inside the repo.
    - Extract source snippets around failing lines.
    - Search for symbols/entities such as missing keys, table names, env vars.
    """

    def __init__(self, repo_path: str):
        self.repo_root = Path(repo_path).resolve()
        self.files = self._index_files()

    def _index_files(self) -> list[Path]:
        if not self.repo_root.exists():
            return []

        indexed: list[Path] = []

        for root, dirs, files in os.walk(self.repo_root):
            # Avoid common noisy directories.
            dirs[:] = [
                d for d in dirs
                if d not in {
                    ".git",
                    "__pycache__",
                    "node_modules",
                    ".venv",
                    "venv",
                    "dist",
                    "build",
                    ".pytest_cache",
                }
            ]

            for file_name in files:
                path = Path(root) / file_name
                if path.suffix.lower() in SUPPORTED_EXTENSIONS:
                    indexed.append(path.resolve())

        return indexed

    def _safe_resolve_inside_repo(self, candidate: Path) -> Path | None:
        try:
            resolved = candidate.resolve()
            resolved.relative_to(self.repo_root)
            if resolved.exists() and resolved.is_file():
                return resolved
        except Exception:
            return None

        return None

    def resolve_file(self, file_from_stack: str) -> Path | None:
        """
        Resolves a stack-trace file path to an actual file in the repo.

        Handles:
        - Absolute paths from prod/container logs
        - Relative paths
        - Basename matches
        - Suffix matches
        """
        if not file_from_stack:
            return None

        raw = Path(file_from_stack)

        # 1. If absolute path points inside repo.
        if raw.is_absolute():
            inside = self._safe_resolve_inside_repo(raw)
            if inside:
                return inside

        # 2. Try relative to repo root.
        relative_candidate = self.repo_root / file_from_stack
        inside = self._safe_resolve_inside_repo(relative_candidate)
        if inside:
            return inside

        normalized_stack_path = file_from_stack.replace("\\", "/").lower()
        stack_basename = Path(file_from_stack).name.lower()

        # 3. Suffix match.
        for file_path in self.files:
            repo_relative = str(file_path.relative_to(self.repo_root)).replace("\\", "/").lower()
            if normalized_stack_path.endswith(repo_relative) or repo_relative.endswith(normalized_stack_path):
                return file_path

        # 4. Basename match.
        basename_matches = [
            path for path in self.files
            if path.name.lower() == stack_basename
        ]

        if len(basename_matches) == 1:
            return basename_matches[0]

        return None

    def extract_snippet(self, file_path: Path, line: int, radius: int = 8) -> dict[str, Any]:
        try:
            content = file_path.read_text(encoding="utf-8", errors="replace").splitlines()
        except Exception as e:
            return {
                "file": str(file_path),
                "error": f"Failed to read file: {e}",
                "snippet": "",
            }

        if not content:
            return {
                "file": str(file_path),
                "start_line": 0,
                "end_line": 0,
                "snippet": "",
            }

        line = max(1, min(line, len(content)))
        start = max(1, line - radius)
        end = min(len(content), line + radius)

        snippet_lines = []

        for idx in range(start, end + 1):
            marker = ">>" if idx == line else "  "
            snippet_lines.append(f"{marker} {idx:04d}: {content[idx - 1]}")

        return {
            "file": str(file_path),
            "relative_file": str(file_path.relative_to(self.repo_root)),
            "requested_line": line,
            "start_line": start,
            "end_line": end,
            "snippet": "\n".join(snippet_lines),
        }

    def get_context_for_stack_frames(self, stack_frames: list[dict[str, Any]]) -> list[dict[str, Any]]:
        contexts = []

        seen = set()

        for frame in stack_frames:
            file_name = frame.get("file")
            line = frame.get("line")

            if not file_name or not line:
                continue

            resolved = self.resolve_file(str(file_name))

            if not resolved:
                continue

            key = (str(resolved), int(line))

            if key in seen:
                continue

            seen.add(key)

            snippet = self.extract_snippet(resolved, int(line))

            contexts.append({
                "type": "stack_frame_context",
                "frame": frame,
                "context": snippet,
            })

        return contexts

    def search_entities(self, entities: dict[str, Any], max_results: int = 20) -> list[dict[str, Any]]:
        """
        Searches the repo for useful extracted entities:
        - missing keys
        - env vars
        - table names
        - error strings
        """
        search_terms = set()

        for key in [
            "missing_keys",
            "env_vars",
            "table_names",
            "invalid_placeholders",
            "exception_types",
        ]:
            for value in entities.get(key, []):
                if value:
                    search_terms.add(str(value))

        if not search_terms:
            return []

        results: list[dict[str, Any]] = []

        for file_path in self.files:
            if len(results) >= max_results:
                break

            try:
                text = file_path.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue

            lines = text.splitlines()

            for term in search_terms:
                if len(results) >= max_results:
                    break

                if term.lower() not in text.lower():
                    continue

                for idx, line in enumerate(lines, start=1):
                    if term.lower() in line.lower():
                        snippet = self.extract_snippet(file_path, idx, radius=3)
                        results.append({
                            "type": "entity_search_context",
                            "term": term,
                            "file": str(file_path.relative_to(self.repo_root)),
                            "line": idx,
                            "context": snippet,
                        })
                        break

        return results

    def build_context(self, features: dict[str, Any]) -> list[dict[str, Any]]:
        stack_context = self.get_context_for_stack_frames(features.get("stack_frames", []))
        entity_context = self.search_entities(features.get("entities", {}))

        return stack_context + entity_context
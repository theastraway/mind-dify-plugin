"""Turn MIND API responses into short text an LLM can read."""

from __future__ import annotations

from typing import Any


def format_context(data: dict[str, Any]) -> str:
    lines: list[str] = []
    for section in data.get("sections") or []:
        name = str(section.get("section", "")).upper()
        status = section.get("status", "")
        lines.append(f"## {name} ({status})" if status else f"## {name}")
        for item in section.get("items") or []:
            text = str(item.get("text", "")).strip()
            date = item.get("date")
            lines.append(f"- {text} [{date}]" if date else f"- {text}")
        if section.get("error"):
            lines.append(f"(error: {section['error']})")
        lines.append("")
    return "\n".join(lines).strip() or "MIND returned no context."


def format_todos(data: dict[str, Any]) -> str:
    todos = data.get("todos") or []
    if not todos:
        return "No to-dos match."
    lines = []
    for t in todos:
        parts = [f"[{t.get('status', '?')}]", str(t.get("title", "")).strip()]
        if t.get("priority") and t.get("priority") != "none":
            parts.append(f"(priority {t['priority']})")
        if t.get("due_date"):
            parts.append(f"(due {t['due_date']})")
        if t.get("project_title"):
            parts.append(f"in {t['project_title']}")
        parts.append(f"id {t.get('todo_id') or t.get('id')}")
        lines.append("- " + " ".join(p for p in parts if p))
    return "\n".join(lines)


def todo_summary(t: dict[str, Any]) -> dict[str, Any]:
    keys = ("todo_id", "title", "status", "priority", "due_date", "project_id", "project_title", "workspace_id")
    return {k: t.get(k) for k in keys if k in t}


def format_projects(projects: list[dict[str, Any]]) -> str:
    if not projects:
        return "No projects found."
    return "\n".join(
        f"- {p.get('title') or p.get('name')} (project_id {p.get('project_id') or p.get('id')}, "
        f"workspace {p.get('workspace_name') or p.get('workspace_id')})"
        for p in projects
    )

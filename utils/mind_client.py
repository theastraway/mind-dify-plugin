"""Minimal client for the MIND Developer REST API (https://m-i-n-d.ai/developer).

Endpoint shapes match the official MIND MCP server and the sibling packages
(theastraway/mind-ai-sdk, mind-mastra, mind-langchainjs). The API key is sent
only in the ``X-API-Key`` header and is never included in errors or logs.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx

DEFAULT_BASE_URL = "https://m-i-n-d.ai/developer/v1"
DEFAULT_TIMEOUT = 60.0
USER_AGENT = "mind-dify-plugin/0.1.0"
QUERY_MODES = ("mix", "hybrid", "global", "local", "naive")
CONTEXT_SECTIONS = ("soul", "user", "rules", "priorities", "recent")


class MindApiError(Exception):
    """A non-2xx answer from MIND. Carries the status and a trimmed body, never the key."""

    def __init__(self, status: int, body: str):
        self.status = status
        self.body = body
        if status == 401:
            hint = "The MIND API key is invalid or revoked. Create a new one at https://m-i-n-d.ai/developer."
        elif status == 403:
            hint = "The MIND API key lacks a permission this tool needs."
        elif status == 429:
            hint = "MIND rate limit reached; try again shortly."
        else:
            hint = "MIND API request failed."
        super().__init__(f"{hint} (HTTP {status}: {body[:300]})")


def normalize_base_url(base_url: str | None) -> str:
    """Return the API root. Accepts ``https://m-i-n-d.ai`` or ``https://m-i-n-d.ai/developer/v1``."""
    url = (base_url or "").strip().rstrip("/") or DEFAULT_BASE_URL
    if not url.startswith(("https://", "http://")):
        raise ValueError("MIND base URL must start with https://")
    if not url.endswith("/developer/v1"):
        url = f"{url}/developer/v1"
    return url


def split_csv(value: Any) -> list[str]:
    """Turn 'a, b,,c' (or a list) into ['a', 'b', 'c']."""
    if value is None:
        return []
    items = value if isinstance(value, (list, tuple)) else str(value).split(",")
    return [str(s).strip() for s in items if s is not None and str(s).strip()]


def to_int(value: Any) -> int | None:
    """Dify passes numbers as int, float or str; empty means not set."""
    if value is None or value == "":
        return None
    return int(float(value))


class MindClient:
    def __init__(
        self,
        api_key: str,
        base_url: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        transport: httpx.BaseTransport | None = None,
    ):
        if not api_key or not str(api_key).strip():
            raise ValueError("A MIND API key is required. Create one at https://m-i-n-d.ai/developer.")
        self._api_key = str(api_key).strip()
        self.base_url = normalize_base_url(base_url)
        self._timeout = timeout
        self._transport = transport

    @classmethod
    def from_credentials(cls, credentials: dict[str, Any], **kwargs: Any) -> "MindClient":
        return cls(credentials.get("api_key", ""), credentials.get("base_url"), **kwargs)

    def request(
        self,
        method: str,
        path: str,
        json: Any = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        clean_params = {k: v for k, v in (params or {}).items() if v not in (None, "")}
        with httpx.Client(timeout=self._timeout, transport=self._transport) as client:
            try:
                res = client.request(
                    method,
                    f"{self.base_url}{path}",
                    json=json,
                    params=clean_params or None,
                    headers={
                        "X-API-Key": self._api_key,
                        "Accept": "application/json",
                        "User-Agent": USER_AGENT,
                    },
                )
            except httpx.TimeoutException as e:
                raise MindApiError(504, f"request to MIND timed out after {self._timeout:.0f}s") from e
            except httpx.HTTPError as e:
                raise MindApiError(503, f"could not reach MIND: {type(e).__name__}") from e
        if res.status_code >= 400:
            raise MindApiError(res.status_code, res.text)
        if not res.content:
            return {}
        try:
            return res.json()
        except ValueError:
            return {"text": res.text}

    # --- endpoints -------------------------------------------------------

    def profile(self) -> dict[str, Any]:
        """GET /profile: a cheap authenticated read, used to validate the key."""
        return self.request("GET", "/profile")

    def query(self, query: str, mode: str | None = None, max_context_tokens: int | None = None) -> dict[str, Any]:
        """POST /query in retrieve-only mode: MIND's own LLM is not called and no credits are spent."""
        if not query or not str(query).strip():
            raise ValueError("query is required")
        body: dict[str, Any] = {"query": str(query).strip(), "retrieve_only": True}
        if mode:
            if mode not in QUERY_MODES:
                raise ValueError(f"mode must be one of: {', '.join(QUERY_MODES)}")
            body["mode"] = mode
        if max_context_tokens:
            body["max_context_tokens"] = max(1000, min(30000, int(max_context_tokens)))
        return self.request("POST", "/query", json=body)

    def context(
        self,
        sections: list[str] | None = None,
        for_task: str | None = None,
        max_tokens: int | None = None,
    ) -> dict[str, Any]:
        """POST /context: identity, rules, priorities and recent activity."""
        body: dict[str, Any] = {}
        if sections:
            bad = [s for s in sections if s not in CONTEXT_SECTIONS]
            if bad:
                raise ValueError(
                    f"unknown context section(s): {', '.join(bad)}; use {', '.join(CONTEXT_SECTIONS)}"
                )
            body["sections"] = sections
        if for_task:
            body["for_task"] = for_task
        if max_tokens:
            body["max_tokens"] = max(200, min(50000, int(max_tokens)))
        return self.request("POST", "/context", json=body)

    def create_entry(
        self,
        content: str,
        title: str | None = None,
        tags: list[str] | None = None,
        folder: str | None = None,
    ) -> dict[str, Any]:
        """POST /entries: a PRIVATE entry in the user's knowledge graph (never the public feed)."""
        if not content or not str(content).strip():
            raise ValueError("content is required")
        body: dict[str, Any] = {"content": str(content)}
        if title:
            body["title"] = title
        if tags:
            body["tags"] = tags
        if folder:
            body["folder"] = folder
        return self.request("POST", "/entries", json=body)

    def list_todos(
        self,
        project_id: str | None = None,
        workspace_id: str | None = None,
        status: str | None = None,
        q: str | None = None,
        limit: int | None = None,
    ) -> dict[str, Any]:
        """GET /todos with optional filters."""
        return self.request(
            "GET",
            "/todos",
            params={
                "project_id": project_id,
                "workspace_id": workspace_id,
                "status": status,
                "q": q,
                "limit": limit,
            },
        )

    def create_todo(
        self,
        project_id: str,
        title: str,
        description: str | None = None,
        priority: str | None = None,
        due_date: str | None = None,
    ) -> dict[str, Any]:
        """POST /todos: a to-do inside a project."""
        if not project_id or not title:
            raise ValueError("project_id and title are required")
        body: dict[str, Any] = {"project_id": project_id, "title": title}
        if description:
            body["description"] = description
        if priority:
            body["priority"] = priority
        if due_date:
            body["due_date"] = due_date
        return self.request("POST", "/todos", json=body)

    def list_workspaces(self) -> dict[str, Any]:
        return self.request("GET", "/workspaces")

    def list_projects(self, workspace_id: str) -> dict[str, Any]:
        return self.request("GET", f"/workspaces/{quote(workspace_id, safe='')}/projects")

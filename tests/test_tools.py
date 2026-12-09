from pathlib import Path

import pytest
import yaml
from dify_plugin.entities.tool import ToolInvokeMessage
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from provider.mind import MindProvider
from tools.mind_context import MindContextTool
from tools.mind_create_todo import MindCreateTodoTool
from tools.mind_list_projects import MindListProjectsTool
from tools.mind_list_todos import MindListTodosTool
from tools.mind_query import MindQueryTool
from tools.mind_remember import MindRememberTool

ROOT = Path(__file__).resolve().parents[1]


def run(tool_cls, creds, params):
    msgs = list(tool_cls.from_credentials(creds)._invoke(params))
    text = "\n".join(m.message.text for m in msgs if m.type == ToolInvokeMessage.MessageType.TEXT)
    js = [m.message.json_object for m in msgs if m.type == ToolInvokeMessage.MessageType.JSON]
    return text, (js[0] if js else None)


def test_provider_validates_with_one_cheap_call(api, creds):
    api.on("GET", "/developer/v1/profile", body={"username": "u"})
    MindProvider()._validate_credentials(creds)
    assert len(api.requests) == 1


def test_provider_rejects_bad_key(api):
    api.on("GET", "/developer/v1/profile", status=401, body={"detail": "Invalid or revoked API key."})
    with pytest.raises(ToolProviderCredentialValidationError):
        MindProvider()._validate_credentials({"api_key": "mind_bad"})


def test_provider_rejects_missing_key():
    with pytest.raises(ToolProviderCredentialValidationError):
        MindProvider()._validate_credentials({})


def test_query(api, creds):
    api.on("POST", "/developer/v1/query", body={"response": "Ada leads Project X.", "sources": ["[1] doc"], "mode": "mix"})
    text, js = run(MindQueryTool, creds, {"query": "Who leads Project X?", "max_context_tokens": 4000})
    assert text == "Ada leads Project X."
    assert js["sources"] == ["[1] doc"]
    assert api.last_json()["retrieve_only"] is True


def test_query_empty_says_query_missed(api, creds):
    api.on("POST", "/developer/v1/query", body={"response": "", "empty": True})
    text, js = run(MindQueryTool, creds, {"query": "nothing"})
    assert "not that the thing does not exist" in text
    assert js["empty"] is True


def test_query_retries_once_on_unflagged_blank_response(api, creds):
    replies = iter([{"response": ""}, {"response": "Second try."}])
    api.routes[("POST", "/developer/v1/query")] = lambda _r: __import__("httpx").Response(200, json=next(replies))
    text, _ = run(MindQueryTool, creds, {"query": "flaky"})
    assert text == "Second try."
    assert len(api.requests) == 2


def test_query_flagged_empty_does_not_retry(api, creds):
    api.on("POST", "/developer/v1/query", body={"response": "", "empty": True})
    run(MindQueryTool, creds, {"query": "nothing"})
    assert len(api.requests) == 1


def test_remember_writes_private_entry_with_tags(api, creds):
    api.on("POST", "/developer/v1/entries", body={"id": "e1", "title": "Prefers Neovim"})
    text, js = run(MindRememberTool, creds, {"content": "Ada prefers Neovim.", "title": "Prefers Neovim", "tags": "dify, prefs"})
    body = api.last_json()
    assert body == {"content": "Ada prefers Neovim.", "title": "Prefers Neovim", "tags": ["dify", "prefs"]}
    assert "type" not in body  # entries endpoint is always private; no feed_post path exists
    assert "private entry" in text and "e1" in text
    assert js["id"] == "e1"


def test_context_formats_sections(api, creds):
    api.on(
        "POST",
        "/developer/v1/context",
        body={"sections": [{"section": "user", "status": "ok", "items": [{"text": "Ada, engineer", "date": "2026-12-01"}]}]},
    )
    text, _ = run(MindContextTool, creds, {"sections": "user", "max_tokens": 1000, "for_task": "write a reply"})
    assert "## USER (ok)" in text and "Ada, engineer [2026-12-01]" in text
    assert api.last_json() == {"sections": ["user"], "for_task": "write a reply", "max_tokens": 1000}


def test_list_todos(api, creds):
    api.on(
        "GET",
        "/developer/v1/todos",
        body={"todos": [{"todo_id": "t1", "title": "Ship it", "status": "open", "priority": "high", "project_title": "P"}]},
    )
    text, js = run(MindListTodosTool, creds, {"status": "open", "limit": 500})
    assert "[open] Ship it (priority high) in P id t1" in text
    assert js["todos"][0]["todo_id"] == "t1"
    assert api.last.url.params["limit"] == "100"


def test_create_todo(api, creds):
    api.on("POST", "/developer/v1/todos", body={"todo_id": "t2", "title": "Write docs", "status": "open", "secret": "x"})
    text, js = run(MindCreateTodoTool, creds, {"project_id": "p1", "title": "Write docs", "priority": "low"})
    assert api.last_json() == {"project_id": "p1", "title": "Write docs", "priority": "low"}
    assert "t2" in text
    assert "secret" not in js


def test_list_projects_all_workspaces_skips_archived(api, creds):
    api.on(
        "GET",
        "/developer/v1/workspaces",
        body={"workspaces": [{"workspace_id": "w1", "name": "Work"}, {"workspace_id": "w2", "name": "Old", "archived_at": "2026-01-01"}]},
    )
    api.on("GET", "/developer/v1/workspaces/w1/projects", body={"projects": [{"project_id": "p1", "title": "Launch"}]})
    text, js = run(MindListProjectsTool, creds, {})
    assert "Launch (project_id p1, workspace Work)" in text
    assert [p["project_id"] for p in js["projects"]] == ["p1"]
    assert all("/w2/" not in r.url.path for r in api.requests)


def test_yaml_tools_match_python_sources():
    provider = yaml.safe_load((ROOT / "provider/mind.yaml").read_text())
    assert provider["credentials_for_provider"]["api_key"]["type"] == "secret-input"
    assert provider["credentials_for_provider"]["base_url"]["default"] == "https://m-i-n-d.ai/developer/v1"
    for rel in provider["tools"]:
        spec = yaml.safe_load((ROOT / rel).read_text())
        assert (ROOT / spec["extra"]["python"]["source"]).is_file()
        assert spec["identity"]["name"] == Path(rel).stem


def test_manifest_fields():
    m = yaml.safe_load((ROOT / "manifest.yaml").read_text())
    for key in ("author", "name", "version", "icon", "privacy", "repo", "contact"):
        assert m[key]
    assert "dify" not in m["author"]
    assert (ROOT / "_assets" / m["icon"]).is_file()
    assert (ROOT / m["privacy"]).is_file()


# Controlled tag vocabulary enforced by langgenius/dify-plugins governance
# (.github/scripts/governance/check_manifest_tags.py); merge is blocked without one.
DIFY_TAG_VOCABULARY = {
    "agent", "audio", "business", "database", "design", "devtools", "document",
    "education", "entertainment", "finance", "image", "llm", "model_provider",
    "news", "other", "productivity", "rag", "search", "security", "social",
    "translation", "travel", "utilities", "videos", "weather",
}


def test_manifest_tags_use_marketplace_vocabulary():
    m = yaml.safe_load((ROOT / "manifest.yaml").read_text())
    tags = m.get("tags")
    assert isinstance(tags, list) and tags
    assert set(tags) <= DIFY_TAG_VOCABULARY

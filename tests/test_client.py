import pytest

from tests.conftest import FAKE_KEY
from utils.mind_client import DEFAULT_BASE_URL, MindApiError, MindClient, normalize_base_url, split_csv, to_int


def test_base_url_normalization():
    assert normalize_base_url(None) == DEFAULT_BASE_URL
    assert normalize_base_url("") == DEFAULT_BASE_URL
    assert normalize_base_url("https://m-i-n-d.ai") == "https://m-i-n-d.ai/developer/v1"
    assert normalize_base_url("https://m-i-n-d.ai/developer/v1/") == "https://m-i-n-d.ai/developer/v1"
    with pytest.raises(ValueError):
        normalize_base_url("ftp://example.com")


def test_helpers():
    assert split_csv(" a, b,,c ") == ["a", "b", "c"]
    assert split_csv(None) == []
    assert split_csv(["x", " ", "y"]) == ["x", "y"]
    assert to_int("8000") == 8000
    assert to_int(3000.0) == 3000
    assert to_int("") is None


def test_requires_key():
    with pytest.raises(ValueError):
        MindClient("")


def test_sends_key_header_and_user_agent(api):
    api.on("GET", "/developer/v1/profile", body={"username": "u"})
    assert MindClient(FAKE_KEY).profile() == {"username": "u"}
    assert api.last.headers["X-API-Key"] == FAKE_KEY
    assert api.last.headers["User-Agent"].startswith("mind-dify-plugin/")
    assert str(api.last.url) == "https://m-i-n-d.ai/developer/v1/profile"


def test_custom_base_url(api):
    api.on("GET", "/developer/v1/profile", body={})
    MindClient(FAKE_KEY, "https://mind.example.com").profile()
    assert api.last.url.host == "mind.example.com"


def test_query_is_retrieve_only_and_clamps_tokens(api):
    api.on("POST", "/developer/v1/query", body={"response": "ctx"})
    MindClient(FAKE_KEY).query("who is Ada?", mode="mix", max_context_tokens=999999)
    assert api.last_json() == {"query": "who is Ada?", "retrieve_only": True, "mode": "mix", "max_context_tokens": 30000}


def test_query_rejects_bad_mode_and_empty_query():
    c = MindClient(FAKE_KEY)
    with pytest.raises(ValueError):
        c.query("x", mode="bogus")
    with pytest.raises(ValueError):
        c.query("   ")


def test_context_validates_sections(api):
    api.on("POST", "/developer/v1/context", body={"sections": []})
    MindClient(FAKE_KEY).context(sections=["user", "rules"], for_task="t", max_tokens=100)
    assert api.last_json() == {"sections": ["user", "rules"], "for_task": "t", "max_tokens": 200}
    with pytest.raises(ValueError):
        MindClient(FAKE_KEY).context(sections=["secrets"])


def test_list_todos_drops_empty_params(api):
    api.on("GET", "/developer/v1/todos", body={"todos": []})
    MindClient(FAKE_KEY).list_todos(project_id="p1", status=None, q="", limit=5)
    assert dict(api.last.url.params) == {"project_id": "p1", "limit": "5"}


def test_list_projects_escapes_workspace_id(api):
    api.on("GET", "/developer/v1/workspaces/ws/1/projects", body={"projects": []})  # mock matches decoded path
    MindClient(FAKE_KEY).list_projects("ws/1")
    assert api.last.url.raw_path == b"/developer/v1/workspaces/ws%2F1/projects"


@pytest.mark.parametrize("status,needle", [(401, "invalid or revoked"), (403, "permission"), (429, "rate limit"), (500, "failed")])
def test_errors_are_readable_and_never_leak_key(api, status, needle):
    api.on("GET", "/developer/v1/profile", status=status, body={"detail": "nope"})
    with pytest.raises(MindApiError) as err:
        MindClient(FAKE_KEY).profile()
    assert err.value.status == status
    assert needle in str(err.value)
    assert FAKE_KEY not in str(err.value)


def test_network_error_is_wrapped(monkeypatch):
    import httpx

    import utils.mind_client as mc

    def boom(_req):
        raise httpx.ConnectError("down")

    real = httpx.Client
    monkeypatch.setattr(mc.httpx, "Client", lambda *a, **k: real(*a, **{**k, "transport": httpx.MockTransport(boom)}))
    with pytest.raises(MindApiError) as err:
        MindClient(FAKE_KEY).profile()
    assert err.value.status == 503
    assert FAKE_KEY not in str(err.value)

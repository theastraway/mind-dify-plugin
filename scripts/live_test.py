"""Live smoke test of the plugin's tools against prod MIND. Reads keys from env; never prints them.

MIND_TEST_KEY  -> validation, query, context, remember (writes ONE private entry)
MIND_LIFE_KEY  -> list_projects, list_todos (read-only)
"""

import json
import os
import sys

sys.path.insert(0, sys.argv[1])

from dify_plugin.entities.tool import ToolInvokeMessage  # noqa: E402

from provider.mind import MindProvider  # noqa: E402
from tools.mind_context import MindContextTool  # noqa: E402
from tools.mind_list_projects import MindListProjectsTool  # noqa: E402
from tools.mind_list_todos import MindListTodosTool  # noqa: E402
from tools.mind_query import MindQueryTool  # noqa: E402
from tools.mind_remember import MindRememberTool  # noqa: E402


def run(cls, creds, params):
    msgs = list(cls.from_credentials(creds)._invoke(params))
    text = "\n".join(m.message.text for m in msgs if m.type == ToolInvokeMessage.MessageType.TEXT)
    js = [m.message.json_object for m in msgs if m.type == ToolInvokeMessage.MessageType.JSON]
    return text, (js[0] if js else None)


test = {"api_key": os.environ["MIND_TEST_KEY"]}
life = {"api_key": os.environ["MIND_LIFE_KEY"]}

MindProvider()._validate_credentials(test)
print("validate: ok")
try:
    MindProvider()._validate_credentials({"api_key": "mind_invalid_live_check"})
    print("validate bad key: UNEXPECTEDLY PASSED")
except Exception as e:
    print("validate bad key: rejected ->", str(e)[:120])

text, js = run(MindQueryTool, test, {"query": "MIND developer API", "max_context_tokens": 2000})
print("query:", len(text), "chars; sources:", len((js or {}).get("sources") or []), "; empty:", (js or {}).get("empty"))

text, _ = run(MindContextTool, test, {"sections": "priorities", "max_tokens": 500})
print("context:", text.splitlines()[0] if text else "(empty)", "...", len(text), "chars")

text, js = run(
    MindRememberTool,
    test,
    {
        "title": "Dify plugin live test",
        "content": "Live test of the MIND Dify plugin (theastraway/mind-dify-plugin v0.1.0) writing a private entry through POST /developer/v1/entries.",
        "tags": "dify, dify-plugin, live-test",
    },
)
print("remember:", text)
print("remember json:", json.dumps(js))

text, js = run(MindListProjectsTool, life, {})
print("list_projects:", len(js["projects"]), "projects; truncated:", js["truncated"])

text, js = run(MindListTodosTool, life, {"status": "open", "limit": 3})
print("list_todos:", len(js["todos"]), "todos; first line:", text.splitlines()[0][:80] if text else "")

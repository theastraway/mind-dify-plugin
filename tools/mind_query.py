from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from utils.mind_client import MindClient, to_int


class MindQueryTool(Tool):
    """POST /query, retrieve-only: returns graph context for the agent's own model to read."""

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        client = MindClient.from_credentials(self.runtime.credentials)
        args = dict(
            query=str(tool_parameters.get("query") or ""),
            mode=tool_parameters.get("mode") or None,
            max_context_tokens=to_int(tool_parameters.get("max_context_tokens")),
        )
        data = client.query(**args)
        text = str(data.get("response") or "").strip()
        if not text and not data.get("empty"):
            # A blank response that MIND did not flag as empty is usually a transient retrieval miss.
            # Retrieve-only queries cost no credits, so retry once before reporting nothing found.
            data = client.query(**args)
            text = str(data.get("response") or "").strip()
        if not text or data.get("empty"):
            text = (
                "MIND found nothing for this query. An empty result means the query missed, "
                "not that the thing does not exist: try different wording or name the person, project or document."
            )
        yield self.create_text_message(text)
        yield self.create_json_message(
            {"sources": data.get("sources") or [], "mode": data.get("mode"), "empty": bool(data.get("empty"))}
        )

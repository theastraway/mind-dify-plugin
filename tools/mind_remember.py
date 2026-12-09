from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from utils.mind_client import MindClient, split_csv


class MindRememberTool(Tool):
    """POST /entries: always a PRIVATE entry, never a public feed post."""

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        client = MindClient.from_credentials(self.runtime.credentials)
        tags = split_csv(tool_parameters.get("tags"))
        data = client.create_entry(
            str(tool_parameters.get("content") or ""),
            title=(tool_parameters.get("title") or None),
            tags=tags or None,
            folder=(tool_parameters.get("folder") or None),
        )
        entry_id = data.get("id") or data.get("entry_id")
        title = data.get("title") or tool_parameters.get("title") or ""
        yield self.create_text_message(f"Saved to MIND as a private entry{f' ({title})' if title else ''}, id {entry_id}.")
        yield self.create_json_message({"id": entry_id, "title": title, "tags": tags})

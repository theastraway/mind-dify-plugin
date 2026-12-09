from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from utils.formatting import format_context
from utils.mind_client import MindClient, split_csv, to_int


class MindContextTool(Tool):
    """POST /context: identity, rules, priorities and recent activity."""

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        client = MindClient.from_credentials(self.runtime.credentials)
        data = client.context(
            sections=split_csv(tool_parameters.get("sections")) or None,
            for_task=(tool_parameters.get("for_task") or None),
            max_tokens=to_int(tool_parameters.get("max_tokens")),
        )
        yield self.create_text_message(format_context(data))

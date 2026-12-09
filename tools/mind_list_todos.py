from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from utils.formatting import format_todos, todo_summary
from utils.mind_client import MindClient, to_int


class MindListTodosTool(Tool):
    """GET /todos with optional project, status, text and limit filters."""

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        client = MindClient.from_credentials(self.runtime.credentials)
        limit = to_int(tool_parameters.get("limit")) or 20
        data = client.list_todos(
            project_id=(tool_parameters.get("project_id") or None),
            status=(tool_parameters.get("status") or None),
            q=(tool_parameters.get("q") or None),
            limit=max(1, min(100, limit)),
        )
        yield self.create_text_message(format_todos(data))
        yield self.create_json_message({"todos": [todo_summary(t) for t in data.get("todos") or []]})

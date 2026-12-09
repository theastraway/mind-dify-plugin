from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from utils.formatting import todo_summary
from utils.mind_client import MindClient


class MindCreateTodoTool(Tool):
    """POST /todos: a to-do inside a MIND project."""

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        client = MindClient.from_credentials(self.runtime.credentials)
        data = client.create_todo(
            str(tool_parameters.get("project_id") or "").strip(),
            str(tool_parameters.get("title") or "").strip(),
            description=(tool_parameters.get("description") or None),
            priority=(tool_parameters.get("priority") or None),
            due_date=(tool_parameters.get("due_date") or None),
        )
        todo = todo_summary(data)
        yield self.create_text_message(f"Created MIND to-do '{todo.get('title')}', id {todo.get('todo_id')}.")
        yield self.create_json_message(todo)

from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from utils.formatting import format_projects
from utils.mind_client import MindClient

MAX_WORKSPACES = 25


class MindListProjectsTool(Tool):
    """GET /workspaces and /workspaces/{id}/projects."""

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        client = MindClient.from_credentials(self.runtime.credentials)
        workspace_id = (tool_parameters.get("workspace_id") or "").strip()
        if workspace_id:
            workspaces = [{"workspace_id": workspace_id, "name": workspace_id}]
            truncated = False
        else:
            all_ws = [w for w in client.list_workspaces().get("workspaces") or [] if not w.get("archived_at")]
            workspaces = all_ws[:MAX_WORKSPACES]
            truncated = len(all_ws) > MAX_WORKSPACES
        projects: list[dict[str, Any]] = []
        for ws in workspaces:
            for p in client.list_projects(ws["workspace_id"]).get("projects") or []:
                projects.append(
                    {
                        "project_id": p.get("project_id"),
                        "title": p.get("title"),
                        "status": p.get("status"),
                        "workspace_id": ws["workspace_id"],
                        "workspace_name": ws.get("name"),
                    }
                )
        text = format_projects(projects)
        if truncated:
            text += f"\n(Only the first {MAX_WORKSPACES} workspaces were listed; pass workspace_id to see others.)"
        yield self.create_text_message(text)
        yield self.create_json_message({"projects": projects, "truncated": truncated})

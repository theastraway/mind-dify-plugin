from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from utils.mind_client import MindClient


class MindProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        """One cheap authenticated read (GET /profile) proves the key and base URL work."""
        try:
            MindClient.from_credentials(credentials, timeout=20.0).profile()
        except Exception as e:
            raise ToolProviderCredentialValidationError(str(e)) from e

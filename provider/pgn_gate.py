from dify_plugin import ToolProvider


class PgnGateProvider(ToolProvider):
    """The tool works entirely in the plugin runtime."""

    def _validate_credentials(self, credentials: dict) -> None:
        return None

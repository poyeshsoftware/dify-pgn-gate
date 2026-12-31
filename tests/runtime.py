"""Call a locally packaged plugin through Dify's official integration driver."""

import os
import sys
from pathlib import Path

from dify_plugin.config.integration_config import IntegrationConfig
from dify_plugin.core.entities.plugin.request import (
    PluginInvokeType,
    ToolActions,
    ToolInvokeRequest,
)
from dify_plugin.entities.tool import ToolInvokeMessage
from dify_plugin.integration.run import PluginRunner

examples = Path(__file__).resolve().parents[1] / "examples"
package = Path(sys.argv[1]).resolve(strict=True)
config = IntegrationConfig(dify_cli_path=os.environ["DIFY_CLI_PATH"])
with PluginRunner(config=config, plugin_package_path=str(package)) as runner:
    for name, code in [("nested", "OK"), ("corner", "OK"), ("repair", "ILLEGAL")]:
        pgn = (examples / (name + ".pgn")).read_text(encoding="utf-8")
        payload = ToolInvokeRequest(
            user_id="local",
            provider="pgn_gate",
            tool="pgn_gate",
            credentials={},
            tool_parameters={"pgn": pgn},
        )
        messages = list(
            runner.invoke(
                PluginInvokeType.Tool,
                ToolActions.InvokeTool,
                payload=payload,
                response_type=ToolInvokeMessage,
            )
        )
        assert len(messages) == 1, len(messages)
        result = messages[0].model_dump(mode="json")["message"]["json_object"]
        assert result["code"] == code, result
        print(name, result["code"], result["plies_checked"])

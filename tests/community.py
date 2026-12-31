"""Test Dify CE request construction and response handling against the actual package."""

import json
import os
import subprocess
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

folder = Path(__file__).resolve().parent
config = IntegrationConfig(dify_cli_path=os.environ["DIFY_CLI_PATH"])
package = str(Path(sys.argv[1]).resolve(strict=True))
adapter = (folder / "ce_adapter.py").read_text(encoding="utf-8")
args = [
    "docker",
    "run",
    "--rm",
    "-i",
    "--network",
    "none",
    "--entrypoint",
    "python",
    "langgenius/dify-api:1.21.1",
    "-u",
    "-c",
    adapter,
]
expected = {"nested": "OK", "corner": "OK", "repair": "ILLEGAL"}
seen = []
with (
    PluginRunner(config=config, plugin_package_path=package) as runner,
    subprocess.Popen(
        args, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as ce,
):
    for line in ce.stdout:
        label, _, data = line.strip().partition(" ")
        if label == "EXAMPLE":
            assert data in expected
            name = data
            pgn = (folder.parent / "examples" / (name + ".pgn")).read_text(
                encoding="utf-8"
            )
            print(json.dumps(pgn), file=ce.stdin, flush=True)
        elif label == "DISPATCH":
            request = ToolInvokeRequest(user_id="local", **json.loads(data))
            assert request.tool_parameters == {"pgn": pgn} and not request.credentials
            result = list(
                runner.invoke(
                    PluginInvokeType.Tool,
                    ToolActions.InvokeTool,
                    payload=request,
                    response_type=ToolInvokeMessage,
                )
            )
            assert len(result) == 1
            print(result[0].model_dump_json(), file=ce.stdin, flush=True)
        elif label == "REPORT":
            obj = json.loads(data)
            assert obj["code"] == expected[name]
            seen.append(name)
            print(name, obj["code"], obj["plies_checked"])
    assert ce.wait(timeout=45) == 0
assert sorted(seen) == sorted(expected)

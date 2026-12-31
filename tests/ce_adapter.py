"""Run inside the unmodified Dify 1.21.1 API image, with no external network."""

import json
import sys

import httpx
from core.plugin.impl.tool import CredentialType, PluginToolManager


def dispatch(request):
    """Transport only. The host actually runs the submitted package."""
    assert request.method == "POST"
    assert request.url.path.endswith("/dispatch/tool/invoke")
    request_data = json.loads(request.content)
    print("DISPATCH " + json.dumps(request_data["data"]), flush=True)
    message = json.loads(sys.stdin.readline())
    response = {"code": 0, "data": message, "message": ""}
    return httpx.Response(200, text="data: " + json.dumps(response) + "\n\n")


with httpx.Client(transport=httpx.MockTransport(dispatch)) as transport:
    proxy = PluginToolManager(httpx_client=transport)
    for name in ("nested", "corner", "repair"):
        # The host provides one public fixture in response to each request.
        print("EXAMPLE " + name, flush=True)
        score = json.loads(sys.stdin.readline())
        replies = list(
            proxy.invoke(
                tenant_id="test",
                user_id="local",
                tool_provider="poyeshsoftware/pgn_gate/pgn_gate",
                tool_name="pgn_gate",
                credentials={},
                credential_type=CredentialType.UNAUTHORIZED,
                tool_parameters={"pgn": score},
            )
        )
        assert len(replies) == 1
        decoded = replies[0].model_dump(mode="json")["message"]["json_object"]
        print("REPORT " + json.dumps(decoded), flush=True)

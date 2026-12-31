"""Self-check: both patches still apply to this tree, and only llm_provider-* headers are dropped."""

import ast
import asyncio
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from azox_provider_headers_middleware import AzoxProviderHeadersMiddleware  # noqa: E402

HEADERS = [(b"llm_provider-x-request-id", b"1"), (b"LLM_Provider-Foo", b"2"), (b"x-litellm-model", b"3")]


def names(forward):
    sent = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": list(HEADERS)})
        await send({"type": "http.response.body", "body": b"ok"})

    async def send(message):
        sent.append(message)

    asyncio.run(AzoxProviderHeadersMiddleware(app, lambda: forward)({"type": "http"}, None, send))
    assert sent[1]["body"] == b"ok"
    return [name for name, _ in sent[0]["headers"]]


assert names(True) == [name for name, _ in HEADERS]
assert names(False) == [b"x-litellm-model"]

SITE = "/app/.venv/lib/python3.13/site-packages/"


def patched(script_name, module):
    script = (HERE / script_name).read_text()
    assert SITE + module in script
    with tempfile.TemporaryDirectory() as tmp:
        copy = pathlib.Path(tmp) / "module.py"
        copy.write_text((HERE.parents[1] / module).read_text())
        exec(script.replace(SITE + module, str(copy)), {})
        source = copy.read_text()
    ast.parse(source)
    return source


assert patched("patch_proxy.py", "litellm/proxy/proxy_server.py").count("AzoxProviderHeadersMiddleware") == 2
patched("patch_image_edit.py", "litellm/llms/openai/image_edit/transformation.py")
print("overlay self-check ok")

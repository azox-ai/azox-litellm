import pathlib
import sys

p = pathlib.Path("/app/.venv/lib/python3.13/site-packages/litellm/proxy/proxy_server.py")
src = p.read_text()

anchor = "app.add_middleware(LiteLLMResponseHeadersMiddleware, include_litellm_headers=_include_litellm_headers)\n"
if src.count(anchor) != 1:
    sys.exit(f"anchor count {src.count(anchor)}")
addition = '''

def _forward_llm_provider_headers() -> bool:
    # Azox opt-out (azox-litellm c1637f47). Default True keeps every header.
    return getattr(litellm, "forward_llm_provider_headers", True) is not False


app.add_middleware(AzoxProviderHeadersMiddleware, forward_llm_provider_headers=_forward_llm_provider_headers)
'''
src = src.replace(anchor, anchor + addition, 1)

imp = "from litellm.proxy.middleware.litellm_response_headers_middleware import LiteLLMResponseHeadersMiddleware\n"
if src.count(imp) != 1:
    sys.exit(f"import count {src.count(imp)}")
src = src.replace(imp, imp + "from litellm.proxy.middleware.azox_provider_headers_middleware import AzoxProviderHeadersMiddleware\n", 1)
p.write_text(src)
print("patched")

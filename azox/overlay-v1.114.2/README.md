# AZOX overlay on LiteLLM v1.114.2

Adds `litellm_settings.forward_llm_provider_headers`. Set it to `false` to drop
`llm_provider-*` response headers; unset or `true` keeps upstream behaviour.
Python clients fail above 100 response headers, which these copies can cause.

This is the source of `zerouter/litellm:v1.114.2-azox.1-c1637f47`, running on
Zerouter. The `c1637f47` in the image name is the v1.112.0 commit this was ported
from, not the source of the image. The upstream tree itself is not modified.

```bash
docker build -t zerouter/litellm:v1.114.2-azox.1 azox/overlay-v1.114.2
uv run --no-project --python 3.13 --with starlette python azox/overlay-v1.114.2/test_overlay.py
```

`patch_proxy.py` stops the build if its anchors in `proxy_server.py` are not found
exactly once, so check it first when moving to a new upstream version.

# AZOX overlay on LiteLLM v1.114.2

The upstream tree itself is not modified. The image adds two changes on top of the
official v1.114.2 image.

| Change | Why | Files | Drop it when |
|---|---|---|---|
| `litellm_settings.forward_llm_provider_headers`. Set it to `false` to drop `llm_provider-*` response headers, unset or `true` keeps upstream behaviour | Python clients fail above 100 response headers, which these copies can cause | `patch_proxy.py`, `azox_provider_headers_middleware.py` | Upstream has the same option |
| `/v1/images/edits` reads a missing or null token count in `usage` as 0 | LocalAI leaves out `input_tokens` and `output_tokens` when they are 0, and upstream then answers HTTP 500 after the image was already made | `patch_image_edit.py`, `test_image.py` | `test_image.py` passes on the plain upstream image |

Images running on Zerouter are named `zerouter/litellm:v1.114.2-azox.<n>-<commit>`.
`azox.1` carries `c1637f47`, the v1.112.0 commit the first change was ported from.
From `azox.2` on, the commit is the one in this repository the image was built from.

```bash
docker build -t zerouter/litellm:v1.114.2-azox.2-<commit> azox/overlay-v1.114.2
uv run --no-project --python 3.13 --with starlette python azox/overlay-v1.114.2/test_overlay.py
```

The build runs `test_image.py` and stops if it fails. Both patch scripts also stop the
build if their anchors are not found exactly once, so check them first when moving to a
new upstream version.

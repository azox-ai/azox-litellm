FROM ghcr.io/berriai/litellm:v1.114.2@sha256:bbd6a42197374609fba9da8ca2e4a48d96cae2c60662d94ecd4627fe3481bec3
USER 0:0
COPY azox_provider_headers_middleware.py /app/.venv/lib/python3.13/site-packages/litellm/proxy/middleware/azox_provider_headers_middleware.py
COPY patch_proxy.py /tmp/patch_proxy.py
RUN python /tmp/patch_proxy.py && rm /tmp/patch_proxy.py
RUN python -c "import ast,pathlib; ast.parse(pathlib.Path('/app/.venv/lib/python3.13/site-packages/litellm/proxy/proxy_server.py').read_text()); import litellm.proxy.middleware.azox_provider_headers_middleware as m; print('overlay-ok', m.__file__)"
COPY patch_image_edit.py test_image.py /tmp/
RUN python /tmp/patch_image_edit.py && python /tmp/test_image.py && rm /tmp/patch_image_edit.py /tmp/test_image.py
USER 65532:65532

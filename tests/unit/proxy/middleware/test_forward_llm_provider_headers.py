"""Client-visible llm_provider-* headers follow forward_llm_provider_headers."""

from collections.abc import Iterator
from typing import Final

import pytest
from fastapi import FastAPI, Response
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient

import litellm
from litellm.proxy.middleware.litellm_response_headers_middleware import LiteLLMResponseHeadersMiddleware

_PROVIDER: Final = "llm_provider-x-ratelimit-limit-requests"
_STANDARD: Final = "x-ratelimit-limit-requests"
_LITELLM: Final = "x-litellm-response-cost"
_COST: Final = "llm_provider-x-litellm-response-cost"


@pytest.fixture(autouse=True)
def restore_header_flags() -> Iterator[None]:
    provider_forwarding: Final = litellm.forward_llm_provider_headers
    litellm_headers: Final = litellm.include_litellm_headers
    yield
    litellm.forward_llm_provider_headers = provider_forwarding
    litellm.include_litellm_headers = litellm_headers


def _client(forward_provider_headers: bool, include_litellm_headers: bool) -> TestClient:
    litellm.forward_llm_provider_headers = forward_provider_headers
    litellm.include_litellm_headers = include_litellm_headers
    app: Final = FastAPI()
    app.add_middleware(
        LiteLLMResponseHeadersMiddleware,
        include_litellm_headers=lambda: litellm.include_litellm_headers is not False,
        forward_llm_provider_headers=lambda: litellm.forward_llm_provider_headers is not False,
    )

    @app.get("/reply")
    def reply(streaming: bool = False) -> Response:
        headers: Final = {
            _PROVIDER: "80",
            _STANDARD: "80",
            _LITELLM: "0.01",
            _COST: "0.01",
            "request-id": "req",
            "retry-after": "2",
        }
        if streaming:
            return StreamingResponse(iter([b"hello", b" world"]), headers=headers)
        return Response(b"hello world", headers=headers)

    return TestClient(app)


@pytest.mark.parametrize("streaming", [False, True])
@pytest.mark.parametrize("include_litellm_headers", [True, False])
def test_default_forwards_provider_headers(streaming: bool, include_litellm_headers: bool) -> None:
    with _client(True, include_litellm_headers) as client:
        response: Final = client.get("/reply", params={"streaming": streaming})
    assert response.content == b"hello world"
    assert response.headers[_PROVIDER] == "80"
    assert response.headers[_COST] == "0.01"
    assert response.headers[_STANDARD] == "80"
    assert response.headers["request-id"] == "req"
    assert response.headers["retry-after"] == "2"
    if include_litellm_headers:
        assert response.headers[_LITELLM] == "0.01"
    else:
        assert _LITELLM not in response.headers


@pytest.mark.parametrize("streaming", [False, True])
def test_disabled_forwarding_drops_only_provider_prefixed_headers(streaming: bool) -> None:
    with _client(False, True) as client:
        response: Final = client.get("/reply", params={"streaming": streaming})
    assert response.content == b"hello world"
    assert _PROVIDER not in response.headers
    assert _COST not in response.headers
    assert response.headers[_STANDARD] == "80"
    assert response.headers[_LITELLM] == "0.01"
    assert response.headers["request-id"] == "req"
    assert response.headers["retry-after"] == "2"


def test_disabled_forwarding_keeps_response_under_one_hundred_headers() -> None:
    app: Final = FastAPI()
    app.add_middleware(
        LiteLLMResponseHeadersMiddleware,
        include_litellm_headers=lambda: True,
        forward_llm_provider_headers=lambda: False,
    )

    @app.get("/many")
    def many() -> Response:
        headers: Final = {f"llm_provider-upstream-{index}": "1" for index in range(80)}
        headers.update({f"x-ratelimit-{index}": "1" for index in range(5)})
        headers["x-litellm-call-id"] = "call"
        return Response(b"ok", headers=headers)

    with TestClient(app) as client:
        response: Final = client.get("/many")
    provider_headers: Final = [name for name in response.headers if name.startswith("llm_provider-")]
    assert provider_headers == []
    assert len(response.headers) < 100


@pytest.mark.parametrize("name", ["LLM_PROVIDER-Request-Id", "Llm_Provider-x-litellm-response-cost"])
def test_disabled_forwarding_matches_provider_prefix_case_insensitively(name: str) -> None:
    app: Final = FastAPI()
    app.add_middleware(
        LiteLLMResponseHeadersMiddleware,
        include_litellm_headers=lambda: True,
        forward_llm_provider_headers=lambda: False,
    )

    @app.get("/mixed")
    def mixed() -> Response:
        return Response(b"ok", headers={name: "value", "request-id": "req"})

    with TestClient(app) as client:
        response: Final = client.get("/mixed")
    assert name.lower() not in response.headers
    assert response.headers["request-id"] == "req"

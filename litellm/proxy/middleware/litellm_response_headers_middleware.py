"""Apply the proxy's response-header opt-outs, including streams."""

from collections.abc import Callable
from typing import Final

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send


def _drop_prefixed(name: bytes, include_litellm_headers: bool, forward_llm_provider_headers: bool) -> bool:
    lowered: Final = name.lower()
    if not include_litellm_headers and lowered.startswith(b"x-litellm-"):
        return True
    return not forward_llm_provider_headers and lowered.startswith(b"llm_provider-")


class LiteLLMResponseHeadersMiddleware:
    def __init__(
        self,
        app: ASGIApp,
        include_litellm_headers: Callable[[], bool],
        forward_llm_provider_headers: Callable[[], bool] | None = None,
    ) -> None:
        self.app = app
        self.include_litellm_headers = include_litellm_headers
        self.forward_llm_provider_headers = forward_llm_provider_headers

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_response(message: Message) -> None:
            include_litellm_headers: Final = self.include_litellm_headers()
            forward_llm_provider_headers: Final = (
                True if self.forward_llm_provider_headers is None else self.forward_llm_provider_headers()
            )
            if message["type"] != "http.response.start" or (include_litellm_headers and forward_llm_provider_headers):
                await send(message)
                return
            response: Final[Message] = {
                **message,
                "headers": [
                    (name, value)
                    for name, value in Headers(scope=message).raw
                    if not _drop_prefixed(name, include_litellm_headers, forward_llm_provider_headers)
                ],
            }
            await send(response)

        await self.app(scope, receive, send_response)

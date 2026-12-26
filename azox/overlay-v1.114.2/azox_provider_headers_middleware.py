"""Drop llm_provider-* response headers when litellm.forward_llm_provider_headers is False.

Port of azox-litellm commit c1637f47 onto v1.114.2. Upstream v1.114.2 ships its own
LiteLLMResponseHeadersMiddleware for x-litellm-* (include_litellm_headers); this
separate middleware only carries the llm_provider- opt-out and leaves upstream intact.
"""

from collections.abc import Callable
from typing import Final

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send

_PREFIX: Final = b"llm_provider-"


class AzoxProviderHeadersMiddleware:
    def __init__(self, app: ASGIApp, forward_llm_provider_headers: Callable[[], bool]) -> None:
        self.app = app
        self.forward_llm_provider_headers = forward_llm_provider_headers

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_response(message: Message) -> None:
            if message["type"] != "http.response.start" or self.forward_llm_provider_headers():
                await send(message)
                return
            response: Final[Message] = {
                **message,
                "headers": [
                    (name, value)
                    for name, value in Headers(scope=message).raw
                    if not name.lower().startswith(_PREFIX)
                ],
            }
            await send(response)

        await self.app(scope, receive, send_response)

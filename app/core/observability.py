from collections.abc import Callable
from contextvars import ContextVar

request_id_ctx: ContextVar[str | None] = ContextVar("request_id", default=None)


def get_request_id() -> str | None:
    return request_id_ctx.get()


def bind_request_id(request_id: str) -> Callable[[], None]:
    token = request_id_ctx.set(request_id)

    def reset() -> None:
        request_id_ctx.reset(token)

    return reset

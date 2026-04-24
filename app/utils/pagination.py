from typing import TypeVar

T = TypeVar("T")


def slice_limit_offset(items: list[T], *, limit: int, offset: int) -> list[T]:
    return items[offset : offset + limit]

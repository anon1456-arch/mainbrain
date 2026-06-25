"""In-process async event bus for decoupled component communication."""

from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import Callable, Coroutine
from typing import Any

EventHandler = Callable[..., Coroutine[Any, Any, None]]

_subscribers: dict[str, list[EventHandler]] = defaultdict(list)


def subscribe(event_type: str, handler: EventHandler) -> None:
    _subscribers[event_type].append(handler)


def unsubscribe(event_type: str, handler: EventHandler) -> None:
    _subscribers[event_type] = [h for h in _subscribers[event_type] if h is not handler]


async def publish(event_type: str, payload: Any = None) -> None:
    for handler in _subscribers.get(event_type, []):
        asyncio.create_task(handler(payload))

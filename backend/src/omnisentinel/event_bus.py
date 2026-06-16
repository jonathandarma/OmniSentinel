import asyncio
from collections import defaultdict
from collections.abc import AsyncIterator

from omnisentinel.models import ReasoningEvent


class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[str, set[asyncio.Queue[ReasoningEvent]]] = defaultdict(set)

    async def publish(self, event: ReasoningEvent) -> None:
        for queue in list(self._subscribers[event.incident_id]):
            await queue.put(event)

    async def subscribe(self, incident_id: str) -> AsyncIterator[ReasoningEvent]:
        queue: asyncio.Queue[ReasoningEvent] = asyncio.Queue()
        self._subscribers[incident_id].add(queue)
        try:
            while True:
                yield await queue.get()
        finally:
            self._subscribers[incident_id].discard(queue)


event_bus = EventBus()


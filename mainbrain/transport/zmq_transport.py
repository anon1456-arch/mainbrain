"""ZeroMQ-based low-latency IQ data transport."""

from __future__ import annotations

from collections.abc import AsyncIterator

import zmq
import zmq.asyncio


class ZMQPublisher:
    """Publishes IQ data chunks over ZeroMQ PUB socket."""

    def __init__(self, endpoint: str = "tcp://127.0.0.1:5556") -> None:
        self._endpoint = endpoint
        self._ctx: zmq.asyncio.Context | None = None
        self._socket: zmq.asyncio.Socket | None = None

    async def start(self) -> None:
        self._ctx = zmq.asyncio.Context()
        self._socket = self._ctx.socket(zmq.PUB)
        self._socket.bind(self._endpoint)

    async def stop(self) -> None:
        if self._socket:
            self._socket.close()
        if self._ctx:
            self._ctx.term()

    async def publish(self, topic: str, metadata: bytes, data: bytes) -> None:
        if self._socket:
            await self._socket.send_multipart([topic.encode(), metadata, data])


class ZMQSubscriber:
    """Subscribes to IQ data streams over ZeroMQ SUB socket."""

    def __init__(self, endpoint: str = "tcp://127.0.0.1:5556", topic: str = "") -> None:
        self._endpoint = endpoint
        self._topic = topic
        self._ctx: zmq.asyncio.Context | None = None
        self._socket: zmq.asyncio.Socket | None = None

    async def start(self) -> None:
        self._ctx = zmq.asyncio.Context()
        self._socket = self._ctx.socket(zmq.SUB)
        self._socket.connect(self._endpoint)
        self._socket.setsockopt_string(zmq.SUBSCRIBE, self._topic)

    async def stop(self) -> None:
        if self._socket:
            self._socket.close()
        if self._ctx:
            self._ctx.term()

    async def stream(self) -> AsyncIterator[tuple[str, bytes, bytes]]:
        if not self._socket:
            raise RuntimeError("Subscriber not started")
        while True:
            parts = await self._socket.recv_multipart()
            if len(parts) == 3:
                yield parts[0].decode(), parts[1], parts[2]

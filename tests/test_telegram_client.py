# pyright: reportMissingTypeStubs=false
import asyncio
from typing import cast

from analyst.adapters.telegram.client import ClientProtocol, close_private_loop


class FakeClient:
    def __init__(self, record: list[str]) -> None:
        self.record = record

    async def disconnect(self) -> None:
        self.record.append("disconnect")


class FailingClient(FakeClient):
    async def disconnect(self) -> None:
        raise RuntimeError("disconnect failed")


def loop_with_lingering_task(
    record: list[str],
) -> tuple[asyncio.AbstractEventLoop, asyncio.Task[None]]:
    loop = asyncio.new_event_loop()

    async def linger() -> None:
        try:
            await loop.create_future()
        except asyncio.CancelledError:
            record.append("cancelled")
            raise

    task = loop.create_task(linger())
    loop.run_until_complete(asyncio.sleep(0))
    return loop, task


def test_a_working_client_is_disconnected_before_the_tasks_are_cancelled() -> None:
    record: list[str] = []
    loop, _task = loop_with_lingering_task(record)
    close_private_loop(loop, cast(ClientProtocol, FakeClient(record)))
    assert record == ["disconnect", "cancelled"]
    assert loop.is_closed()


def test_a_failing_disconnect_neither_raises_nor_skips_the_cancelling() -> None:
    record: list[str] = []
    loop, _task = loop_with_lingering_task(record)
    close_private_loop(loop, cast(ClientProtocol, FailingClient(record)))
    assert record == ["cancelled"]
    assert loop.is_closed()


def test_without_a_client_the_tasks_are_still_cancelled_and_the_loop_closed() -> None:
    record: list[str] = []
    loop, _task = loop_with_lingering_task(record)
    close_private_loop(loop, None)
    assert record == ["cancelled"]
    assert loop.is_closed()

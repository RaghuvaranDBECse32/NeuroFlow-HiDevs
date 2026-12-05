"""Shared provider contract."""
from dataclasses import dataclass
from typing import AsyncIterator, Protocol


@dataclass
class Completion:
    text: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None


class Provider(Protocol):
    async def complete(self, messages: list[dict], model: str | None = None) -> Completion: ...
    def stream(self, messages: list[dict], model: str | None = None) -> AsyncIterator[str]: ...

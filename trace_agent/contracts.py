"""Version 1 of the framework's internal integration contract."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal, Protocol

PLUGIN_API_VERSION = 1
ReadStatus = Literal["available", "partial", "unavailable"]


@dataclass(frozen=True)
class Case:
    sample_id: str
    query: str
    verdict: str
    final_output: str


@dataclass(frozen=True)
class ErrorType:
    id: str
    definition: str


@dataclass(frozen=True)
class View:
    id: str
    description: str


@dataclass(frozen=True)
class TraceIndex:
    sample_id: str
    snapshot_id: str
    views: tuple[View, ...]


@dataclass(frozen=True)
class Evidence:
    id: str
    source: str
    content: str


@dataclass(frozen=True)
class TraceRead:
    snapshot_id: str
    view_id: str
    status: ReadStatus
    evidence: tuple[Evidence, ...] = ()
    note: str = ""
    related_views: tuple[View, ...] = ()


class TraceReader(Protocol):
    """One reader is bound to one case and one frozen trace snapshot."""

    def index(self) -> TraceIndex:
        ...

    def read(self, view_id: str, /) -> TraceRead:
        ...


class Model(Protocol):
    """An internal caller that returns exactly one JSON action."""

    def __call__(
        self, messages: Sequence[Mapping[str, str]], /
    ) -> str | dict[str, Any]:
        ...

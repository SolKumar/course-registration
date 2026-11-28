"""Public contract for single-offering enrollment."""

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from enum import Enum, auto


class EnrollStatus(Enum):
    INVALID_INPUT = auto()
    ALREADY_ENROLLED = auto()
    ALREADY_WAITLISTED = auto()
    PREREQUISITE_NOT_MET = auto()
    ENROLLED = auto()
    WAITLISTED = auto()


class DropStatus(Enum):
    INVALID_INPUT = auto()
    NOT_ENROLLED = auto()
    DROPPED = auto()


@dataclass(frozen=True)
class EnrollResult:
    status: EnrollStatus


@dataclass(frozen=True)
class DropResult:
    status: DropStatus
    promoted_learner_id: str | None = None
    removed_ineligible_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class EnrollmentSnapshot:
    capacity: int
    enrolled: frozenset[str]
    waitlist: tuple[str, ...]


class EnrollmentService:
    def __init__(
        self,
        capacity: int,
        required_prerequisite_ids: Collection[str],
        completions: Mapping[str, Collection[str]],
    ) -> None:
        raise NotImplementedError

    def enroll(self, learner_id: object) -> EnrollResult:
        raise NotImplementedError

    def drop(self, learner_id: object) -> DropResult:
        raise NotImplementedError

    def snapshot(self) -> EnrollmentSnapshot:
        raise NotImplementedError

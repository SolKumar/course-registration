"""In-memory enrollment for a single course offering."""

from collections import deque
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
        valid_capacity = (
            isinstance(capacity, int)
            and not isinstance(capacity, bool)
            and capacity >= 1
        )
        if not valid_capacity:
            raise ValueError("Capacity must be a positive integer")

        self._capacity = capacity
        self._required_prerequisite_ids: frozenset[str] = frozenset(required_prerequisite_ids)
        self._completions: Mapping[str, Collection[str]] = completions
        self._enrolled: set[str] = set()
        self._waitlist: deque[str] = deque()

    def enroll(self, learner_id: object) -> EnrollResult:
        if not isinstance(learner_id, str) or not learner_id.strip():
            return EnrollResult(EnrollStatus.INVALID_INPUT)
        if learner_id in self._enrolled:
            return EnrollResult(EnrollStatus.ALREADY_ENROLLED)

        available_seats = self._capacity - len(self._enrolled)
        if learner_id in self._waitlist:
            return EnrollResult(EnrollStatus.ALREADY_WAITLISTED)
        if not self._is_eligible(learner_id):
            return EnrollResult(EnrollStatus.PREREQUISITE_NOT_MET)

        if available_seats > 0:
            self._enrolled.add(learner_id)
            return EnrollResult(EnrollStatus.ENROLLED)

        self._waitlist.append(learner_id)
        return EnrollResult(EnrollStatus.WAITLISTED)

    def drop(self, learner_id: object) -> DropResult:
        if not isinstance(learner_id, str) or not learner_id.strip():
            return DropResult(DropStatus.INVALID_INPUT)
        if learner_id not in self._enrolled:
            return DropResult(DropStatus.NOT_ENROLLED)

        removed_ineligible_ids: list[str] = []
        promoted_learner_id: str | None = None
        for candidate_id in self._waitlist:
            if self._is_eligible(candidate_id):
                promoted_learner_id = candidate_id
                break
            removed_ineligible_ids.append(candidate_id)

        # Apply the changes after all eligibility checks are complete.
        self._enrolled.remove(learner_id)
        for _ in removed_ineligible_ids:
            self._waitlist.popleft()
        if promoted_learner_id is not None:
            self._waitlist.popleft()
            self._enrolled.add(promoted_learner_id)

        return DropResult(DropStatus.DROPPED, promoted_learner_id, tuple(removed_ineligible_ids))

    def snapshot(self) -> EnrollmentSnapshot:
        return EnrollmentSnapshot(self._capacity, frozenset(self._enrolled), tuple(self._waitlist))

    def _is_eligible(self, learner_id: str) -> bool:
        completed_ids = self._completions.get(learner_id, ())
        return all(required_id in completed_ids for required_id in self._required_prerequisite_ids)

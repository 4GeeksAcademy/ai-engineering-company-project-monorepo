"""
Recruitment domain models — enums and status/stage definitions.

HealthCore-specific business rules for candidate lifecycle management.
Machine-readable values are defined here; human-readable label mappings
are maintained in the service layer and must never leak raw values to the UI.
"""

from enum import Enum


class CandidateStatus(str, Enum):
    """Machine-readable candidate status values."""

    RECEIVED = "received"
    IN_PROGRESS = "in_progress"
    SELECTED = "selected"
    DISCARDED = "discarded"

    @classmethod
    def _missing_(cls, value):
        """Case-insensitive lookup for robustness."""
        for member in cls:
            if member.value.lower() == value.lower():
                return member
        return None


class CandidateStage(str, Enum):
    """Machine-readable candidate stage values."""

    PENDING = "pending"
    REVIEW = "review"
    PERSONAL_INTERVIEW = "personal_interview"
    TECHNICAL_INTERVIEW = "technical_interview"
    OFFER_PRESENTED = "offer_presented"

    @classmethod
    def _missing_(cls, value):
        """Case-insensitive lookup for robustness."""
        for member in cls:
            if member.value.lower() == value.lower():
                return member
        return None


# ────────────────────────────────────────────────────────────
# Human-readable label maps (single source of truth)
# ────────────────────────────────────────────────────────────

STATUS_LABELS: dict[CandidateStatus, str] = {
    CandidateStatus.RECEIVED: "Received",
    CandidateStatus.IN_PROGRESS: "In progress",
    CandidateStatus.SELECTED: "Selected",
    CandidateStatus.DISCARDED: "Discarded",
}

STAGE_LABELS: dict[CandidateStage, str] = {
    CandidateStage.PENDING: "Pending review",
    CandidateStage.REVIEW: "Under review",
    CandidateStage.PERSONAL_INTERVIEW: "Personal interview",
    CandidateStage.TECHNICAL_INTERVIEW: "Technical interview",
    CandidateStage.OFFER_PRESENTED: "Offer presented",
}


def get_status_label(status: CandidateStatus) -> str:
    """Return the human-readable label for a machine-readable status value."""
    return STATUS_LABELS.get(status, status.value)


def get_stage_label(stage: CandidateStage) -> str:
    """Return the human-readable label for a machine-readable stage value."""
    return STAGE_LABELS.get(stage, stage.value)


# ────────────────────────────────────────────────────────────
# Valid transition rules
# ────────────────────────────────────────────────────────────

# Define which status transitions are allowed.
# Key: current status → set of allowed next statuses.
_VALID_STATUS_TRANSITIONS: dict[CandidateStatus, set[CandidateStatus]] = {
    CandidateStatus.RECEIVED: {CandidateStatus.IN_PROGRESS, CandidateStatus.DISCARDED},
    CandidateStatus.IN_PROGRESS: {CandidateStatus.SELECTED, CandidateStatus.DISCARDED},
    CandidateStatus.SELECTED: {CandidateStatus.DISCARDED},
    CandidateStatus.DISCARDED: set(),  # terminal — no transitions out
}

# Define which stage transitions are allowed.
# Key: current stage → set of allowed next stages.
_VALID_STAGE_TRANSITIONS: dict[CandidateStage, set[CandidateStage]] = {
    CandidateStage.PENDING: {CandidateStage.REVIEW, CandidateStage.PERSONAL_INTERVIEW},
    CandidateStage.REVIEW: {CandidateStage.PERSONAL_INTERVIEW, CandidateStage.PENDING},
    CandidateStage.PERSONAL_INTERVIEW: {
        CandidateStage.TECHNICAL_INTERVIEW,
        CandidateStage.OFFER_PRESENTED,
        CandidateStage.REVIEW,
    },
    CandidateStage.TECHNICAL_INTERVIEW: {
        CandidateStage.OFFER_PRESENTED,
        CandidateStage.PERSONAL_INTERVIEW,
    },
    CandidateStage.OFFER_PRESENTED: {CandidateStage.TECHNICAL_INTERVIEW},
}


def is_valid_status_transition(current: CandidateStatus, next_status: CandidateStatus) -> bool:
    """Check whether transitioning from *current* to *next_status* is allowed."""
    allowed = _VALID_STATUS_TRANSITIONS.get(current, set())
    return next_status in allowed


def is_valid_stage_transition(current: CandidateStage, next_stage: CandidateStage) -> bool:
    """Check whether transitioning from *current* to *next_stage* is allowed."""
    allowed = _VALID_STAGE_TRANSITIONS.get(current, set())
    return next_stage in allowed

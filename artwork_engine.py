"""Read-only/revision workflow engine (v0.7 prototype).

A caller supplies the history of exactly one task from its authorized workspace.
The engine returns a new immutable event tuple. It never performs database writes,
uploads files, sends notifications, or approves on behalf of a reviewer.
"""
from dataclasses import dataclass
from datetime import datetime, timezone

TRANSITIONS = {
    "Not started": {"create_revision": "Draft"},
    "Draft": {"submit_proof": "Under review"},
    "Under review": {"request_changes": "Changes requested", "approve_proof": "Approved"},
    "Changes requested": {"create_revision": "Draft"},
    "Approved": {"record_delivery": "Delivered"},
    "Delivered": {},
}
CONFIRMATION_REQUIRED = {"submit_proof", "request_changes", "approve_proof", "record_delivery"}


@dataclass(frozen=True)
class ArtworkEvent:
    task_id: str
    revision: int
    action: str
    stage: str
    timestamp: str
    note: str = ""
    reference: str = ""
    confirmed: bool = False


@dataclass(frozen=True)
class ArtworkState:
    task_id: str
    revision: int = 0
    stage: str = "Not started"
    proof_reference: str = ""
    feedback: str = ""
    delivery_reference: str = ""


def _clean(value, limit, name):
    if not isinstance(value, str):
        raise ValueError(f"{name} must be text.")
    value = value.strip()
    if len(value) > limit:
        raise ValueError(f"{name} exceeds {limit} characters.")
    return value


def _task_id(value):
    return _clean(str(value) if value is not None else "", 128, "Task ID")


def _next_state(state, event):
    if event.task_id != state.task_id:
        raise ValueError("Event belongs to a different task.")
    next_stage = TRANSITIONS[state.stage].get(event.action)
    if next_stage is None or event.stage != next_stage:
        raise ValueError(f"Invalid action for stage: {state.stage}.")
    revision = state.revision + (event.action == "create_revision")
    if type(event.revision) is not int or event.revision != revision:
        raise ValueError("Revision does not match current history.")
    note = _clean(event.note, 2000, "Feedback or note")
    reference = _clean(event.reference, 500, "Artwork reference")
    if event.action in CONFIRMATION_REQUIRED and event.confirmed is not True:
        raise ValueError("Explicit human confirmation is required.")
    if event.action == "request_changes" and not note:
        raise ValueError("Feedback is required when requesting changes.")
    if event.action in ("submit_proof", "record_delivery") and not reference:
        raise ValueError("A proof or delivery reference is required.")
    if event.action == "create_revision":
        return ArtworkState(state.task_id, revision, next_stage)
    return ArtworkState(
        state.task_id, revision, next_stage,
        reference if event.action == "submit_proof" else state.proof_reference,
        note if event.action == "request_changes" else state.feedback,
        reference if event.action == "record_delivery" else state.delivery_reference,
    )


def _timestamp(value):
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError("Event timestamp must be an ISO datetime.") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("Event timestamp must include its timezone.")
    return parsed.astimezone(timezone.utc)


def _replay(task_id, history):
    state = ArtworkState(_task_id(task_id))
    if not state.task_id:
        raise ValueError("Select a valid work record.")
    previous = None
    for event in history:
        if not isinstance(event, ArtworkEvent):
            raise ValueError("Invalid artwork event.")
        timestamp = _timestamp(event.timestamp)
        if previous is not None and timestamp < previous:
            raise ValueError("Artwork events must be in chronological order.")
        state = _next_state(state, event)
        previous = timestamp
    return state, previous


def current_state(task_id, history):
    """Reconstruct the current state without modifying the event log."""
    return _replay(task_id, history)[0]


def transition(task_id, history, action, *, expected_revision, expected_stage,
               note="", reference="", confirmed=False, now=None):
    """Validate and return an appended event tuple.

    Pass the revision and stage the human reviewed. The caller must reload
    the trusted history before saving and enforce authorization/concurrency
    at the storage layer. References are text labels only, not uploaded files.
    """
    history = tuple(history)
    state, previous = _replay(task_id, history)
    if type(expected_revision) is not int or expected_revision != state.revision or expected_stage != state.stage:
        raise ValueError("Artwork changed; reload and review the current revision.")
    next_stage = TRANSITIONS[state.stage].get(action)
    if not next_stage:
        raise ValueError(f"Invalid action for stage: {state.stage}.")
    now = now if now is not None else datetime.now(timezone.utc)
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("Event time must be timezone-aware.")
    now = now.astimezone(timezone.utc)
    if previous is not None and now < previous:
        raise ValueError("New event cannot precede existing history.")
    event = ArtworkEvent(
        task_id=state.task_id,
        revision=state.revision + (action == "create_revision"),
        action=action,
        stage=next_stage,
        timestamp=now.isoformat(),
        note=_clean(note, 2000, "Feedback or note"),
        reference=_clean(reference, 500, "Artwork reference"),
        confirmed=confirmed is True,
    )
    _next_state(state, event)
    return history + (event,)

"""Student state management — JSON file persistence."""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data" / "students"


def _state_path(student_id: str) -> Path:
    """Get the file path for a student's state."""
    return DATA_DIR / f"{student_id}.json"


def create_student(name: str, interests: list[str], subject: str) -> dict:
    """Create a new student and return the initial state."""
    student_id = f"student_{uuid.uuid4().hex[:8]}"

    # Determine first module and topic
    if subject == "math":
        current_module = "algebra_1"
        current_topic = "variables"
    else:
        current_module = "fundamentals"
        current_topic = "what_is_code"

    state = {
        "student_id": student_id,
        "name": name,
        "interests": interests,
        "subject": subject,
        "current_module": current_module,
        "current_topic": current_topic,
        "completed_topics": [],
        "cmfk_history": [],
        "topic_scores": {},
        "conversation_history": [],
        "turn_count": 0,
        "consecutive_correct": 0,
    }

    save_state(state)
    return state


def load_state(student_id: str) -> dict | None:
    """Load a student's state from disk. Returns None if not found."""
    path = _state_path(student_id)
    if not path.exists():
        return None
    with open(path) as f:
        return json.load(f)


def save_state(state: dict) -> None:
    """Persist a student's state to disk."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    path = _state_path(state["student_id"])
    with open(path, "w") as f:
        json.dump(state, f, indent=2)


def add_cmfk_record(state: dict, cmfk: dict, strategy_name: str) -> None:
    """Append a CMFK record to the student's history."""
    state["turn_count"] += 1
    state["cmfk_history"].append({
        "topic": state["current_topic"],
        "turn": state["turn_count"],
        "cmfk": cmfk,
        "strategy": strategy_name,
    })


def add_message(state: dict, role: str, content: str) -> None:
    """Append a message to conversation history."""
    state["conversation_history"].append({
        "role": role,
        "content": content,
    })


def check_mastery(state: dict) -> bool:
    """Check if the current topic has been mastered.

    Mastery criteria:
    - Last 3 CMFK scores all have c >= 0.8 and k >= 0.6
    - OR 3+ consecutive correct answers (consecutive_correct >= 3)
    - AND the strategy router has returned "advance" at least once
    """
    recent = [
        r for r in state["cmfk_history"]
        if r["topic"] == state["current_topic"]
    ]

    if len(recent) < 3:
        return False

    last_3 = recent[-3:]

    # Check CMFK mastery
    cmfk_mastered = all(
        r["cmfk"]["c"] >= 0.8 and r["cmfk"]["k"] >= 0.6
        for r in last_3
    )

    # Check consecutive correct
    consec_mastered = state.get("consecutive_correct", 0) >= 3

    # Check if advance was ever suggested for this topic
    advance_suggested = any(r["strategy"] == "advance" for r in recent)

    return (cmfk_mastered or consec_mastered) and advance_suggested


def advance_topic(state: dict, curriculum: dict) -> str | None:
    """Move student to the next topic. Returns new topic id or None if module complete."""
    subject = state["subject"]
    module = state["current_module"]

    # Get topics for current module
    module_data = curriculum[subject][module]
    topics = module_data["topics"]
    topic_ids = [t["id"] for t in topics]

    # Mark current topic as completed
    if state["current_topic"] not in state["completed_topics"]:
        state["completed_topics"].append(state["current_topic"])

    # Record final score for the topic
    recent = [
        r for r in state["cmfk_history"]
        if r["topic"] == state["current_topic"]
    ]
    if recent:
        state["topic_scores"][state["current_topic"]] = {
            "final_c": recent[-1]["cmfk"]["c"],
            "turns_to_master": len(recent),
        }

    # Find next topic with prerequisites met
    for topic in topics:
        if topic["id"] in state["completed_topics"]:
            continue
        if all(p in state["completed_topics"] for p in topic["prerequisites"]):
            state["current_topic"] = topic["id"]
            state["consecutive_correct"] = 0
            return topic["id"]

    return None  # Module complete


def get_current_topic_data(state: dict, curriculum: dict) -> dict | None:
    """Get the full topic data for the student's current topic."""
    subject = state["subject"]
    module = state["current_module"]
    module_data = curriculum[subject][module]

    for topic in module_data["topics"]:
        if topic["id"] == state["current_topic"]:
            return topic
    return None


def get_progress(state: dict, curriculum: dict) -> dict:
    """Get progress info for the frontend."""
    subject = state["subject"]
    module = state["current_module"]
    module_data = curriculum[subject][module]
    total = len(module_data["topics"])
    completed = len(state["completed_topics"])

    return {
        "module_name": module_data["display_name"],
        "current_topic": state["current_topic"],
        "completed_topics": state["completed_topics"],
        "total_topics": total,
        "completed_count": completed,
        "percentage": round((completed / total) * 100) if total > 0 else 0,
    }


def reset_student(student_id: str) -> dict | None:
    """Reset a student to the beginning, preserving name and interests."""
    state = load_state(student_id)
    if state is None:
        return None

    if state["subject"] == "math":
        state["current_module"] = "algebra_1"
        state["current_topic"] = "variables"
    else:
        state["current_module"] = "fundamentals"
        state["current_topic"] = "what_is_code"

    state["completed_topics"] = []
    state["cmfk_history"] = []
    state["topic_scores"] = {}
    state["conversation_history"] = []
    state["turn_count"] = 0
    state["consecutive_correct"] = 0

    save_state(state)
    return state

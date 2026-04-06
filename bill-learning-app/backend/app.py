"""BILL Learning App — FastAPI backend."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from backend.cmfk_scorer import score_cmfk
from backend.router import select_strategy
from backend.prompt_templates import (
    build_teaching_system_prompt,
    build_teaching_user_prompt,
    build_topic_intro_prompt,
)
from backend.student_state import (
    create_student,
    load_state,
    save_state,
    add_cmfk_record,
    add_message,
    check_mastery,
    advance_topic,
    get_current_topic_data,
    get_progress,
    reset_student,
)
from backend.ollama_client import chat as ollama_chat, generate as ollama_generate

# Load curriculum
CURRICULUM_PATH = Path(__file__).parent / "curriculum.json"
with open(CURRICULUM_PATH) as f:
    CURRICULUM = json.load(f)

app = FastAPI(title="BILL Learning App", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve frontend static files
FRONTEND_DIR = Path(__file__).parent.parent / "frontend"
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


# ── Request/Response models ──────────────────────────────────────────


class OnboardRequest(BaseModel):
    name: str
    interests: list[str]
    subject: str  # "math" or "cs"


class ChatRequest(BaseModel):
    student_id: str
    message: str


# ── Routes ───────────────────────────────────────────────────────────


@app.get("/")
async def serve_index():
    return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.post("/api/onboard")
async def onboard(req: OnboardRequest):
    """Create a new student and return an intro for their first topic."""
    if req.subject not in ("math", "cs"):
        raise HTTPException(400, "subject must be 'math' or 'cs'")

    state = create_student(req.name, req.interests, req.subject)
    topic_data = get_current_topic_data(state, CURRICULUM)

    # Generate topic introduction
    intro_prompt = build_topic_intro_prompt(
        student_name=state["name"],
        interests=state["interests"],
        subject=state["subject"],
        topic_name=topic_data["name"],
        topic_description=topic_data["description"],
        key_concepts=topic_data["key_concepts"],
        previous_topic=None,
    )

    try:
        intro_response = await ollama_generate(intro_prompt)
    except Exception:
        # Fallback if Ollama is not running
        interest_str = " and ".join(req.interests) if req.interests else "things you love"
        intro_response = (
            f"Hey {req.name}! Welcome to BILL — I'm your personal tutor and I'm pumped "
            f"to learn with you! I see you're into {interest_str} — we're going to use that "
            f"to make {req.subject} way more fun.\n\n"
            f"We're starting with **{topic_data['name']}** — {topic_data['description']}. "
            f"This is the foundation for everything that comes next.\n\n"
            f"Let's kick things off easy: what do you think a "
            f"{'variable' if req.subject == 'math' else 'computer program'} is? "
            f"Just tell me in your own words — there's no wrong answer here!"
        )

    add_message(state, "assistant", intro_response)
    save_state(state)

    progress = get_progress(state, CURRICULUM)

    return {
        "student_id": state["student_id"],
        "response": intro_response,
        "topic": topic_data["name"],
        "cmfk": None,
        "progress": progress,
    }


@app.post("/api/chat")
async def chat_endpoint(req: ChatRequest):
    """Process a student message through CMFK scoring → routing → teaching response."""
    state = load_state(req.student_id)
    if state is None:
        raise HTTPException(404, "Student not found")

    topic_data = get_current_topic_data(state, CURRICULUM)
    if topic_data is None:
        raise HTTPException(500, "Current topic not found in curriculum")

    # Save student message
    add_message(state, "user", req.message)

    # ── Call 1: CMFK Scoring ─────────────────────────────────────────
    cmfk = await score_cmfk(
        topic_name=topic_data["name"],
        topic_description=topic_data["description"],
        student_message=req.message,
        history=state["conversation_history"],
    )

    # ── Strategy selection (pure Python) ─────────────────────────────
    strategy = select_strategy(cmfk["c"], cmfk["m"], cmfk["f"], cmfk["k"])

    # Track consecutive correct answers
    if cmfk["c"] >= 0.8 and cmfk["c"] != -1:
        state["consecutive_correct"] = state.get("consecutive_correct", 0) + 1
    elif cmfk["c"] != -1:
        state["consecutive_correct"] = 0

    # Record CMFK
    add_cmfk_record(state, cmfk, strategy["name"])

    # ── Check mastery and possibly advance topic ─────────────────────
    topic_advanced = False
    new_topic_data = None
    if check_mastery(state):
        prev_topic = topic_data["name"]
        new_topic_id = advance_topic(state, CURRICULUM)
        if new_topic_id:
            topic_advanced = True
            new_topic_data = get_current_topic_data(state, CURRICULUM)
            # Override strategy to advance
            strategy = {
                "name": "advance",
                "instruction": (
                    f"The student has mastered '{prev_topic}'! "
                    f"Celebrate briefly, then introduce the new topic: '{new_topic_data['name']}' — "
                    f"{new_topic_data['description']}. "
                    f"Connect it to what they just learned. Use their interests to hook them. "
                    f"Start with an easy example."
                ),
                "tone": "excited, celebratory, forward-looking",
            }

    # ── Call 2: Teaching Response ────────────────────────────────────
    active_topic = new_topic_data if topic_advanced else topic_data
    system_prompt = build_teaching_system_prompt(
        student_name=state["name"],
        interests=state["interests"],
        subject=state["subject"],
        current_topic=active_topic["name"],
        completed_topics=state["completed_topics"],
        cmfk=cmfk,
        strategy=strategy,
    )
    user_prompt = build_teaching_user_prompt(
        history=state["conversation_history"],
        student_message=req.message,
    )

    try:
        messages = [{"role": "user", "content": user_prompt}]
        teaching_response = await ollama_chat(messages, system=system_prompt)
    except Exception:
        # Fallback if Ollama is not running
        teaching_response = _fallback_response(strategy, state["name"], active_topic["name"])

    # Save assistant response
    add_message(state, "assistant", teaching_response)
    save_state(state)

    progress = get_progress(state, CURRICULUM)

    return {
        "response": teaching_response,
        "cmfk": cmfk,
        "strategy": strategy["name"],
        "topic": active_topic["name"],
        "topic_advanced": topic_advanced,
        "progress": progress,
    }


@app.get("/api/state/{student_id}")
async def get_state(student_id: str):
    """Return the full student state."""
    state = load_state(student_id)
    if state is None:
        raise HTTPException(404, "Student not found")

    progress = get_progress(state, CURRICULUM)
    return {
        "state": state,
        "progress": progress,
    }


@app.post("/api/reset/{student_id}")
async def reset(student_id: str):
    """Reset student to beginning."""
    state = reset_student(student_id)
    if state is None:
        raise HTTPException(404, "Student not found")
    return {"message": "Student reset successfully", "student_id": student_id}


def _fallback_response(strategy: dict, student_name: str, topic_name: str) -> str:
    """Generate a basic fallback response when Ollama is unavailable."""
    fallbacks = {
        "acknowledge": f"Ha, I hear you! But let's get back to {topic_name} — we were making great progress!",
        "correct_misconception_gentle": (
            f"That's a really interesting way to think about it, {student_name}! "
            f"You're on the right track, but let me show you something that might shift your thinking a bit..."
        ),
        "correct_misconception_direct": (
            f"Good instinct to question that! Let me clear this up — "
            f"the key idea with {topic_name} is actually a bit different from what you're thinking..."
        ),
        "simplify_and_scaffold": (
            f"No worries at all — let's break this down into smaller pieces. "
            f"Think of it this way... Does that part make sense?"
        ),
        "encourage_and_reinforce": (
            f"Yes! You're actually closer than you think, {student_name}! "
            f"What you said is really solid. Let me show you why..."
        ),
        "advance": (
            f"You crushed it, {student_name}! You've really got a handle on this. "
            f"Ready for the next challenge?"
        ),
        "deepen": (
            f"You've got part of it right, which is great! "
            f"Let me fill in the missing piece with an example..."
        ),
    }
    return fallbacks.get(strategy["name"], f"Let's keep working on {topic_name}!")

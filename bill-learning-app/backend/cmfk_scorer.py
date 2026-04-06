"""CMFK scoring — Call 1 to Gemma 4 on every student message."""

from __future__ import annotations

import json
from backend.ollama_client import generate_json

CMFK_SYSTEM_PROMPT = """You are a cognitive assessment engine for an educational tutoring system. Your job is to analyze a student's message and score their understanding.

You will receive:
- The current topic being taught
- The student's message
- Recent conversation history (last 3-5 turns)

You must return ONLY a JSON object with four scores, no other text:

{
  "c": <float 0.0-1.0>,
  "m": <float 0.0-1.0>,
  "f": <float 0.0-1.0>,
  "k": <float 0.0-1.0>
}

Scoring rules:
- c (correctness): how right is their understanding? 1.0 = perfectly correct, 0.0 = completely wrong.
  IMPORTANT: Be generous with correctness. If the student's answer captures the core idea even in informal/simple language, score c >= 0.6. A rough but directionally correct answer is NOT a low score. Only score c < 0.4 if the answer is fundamentally wrong or misses the point entirely.
- m (misconception): are they holding a wrong mental model? 1.0 = strong misconception, 0.0 = no misconception.
  Only score m >= 0.5 if the student explicitly states something factually incorrect. Incomplete answers are NOT misconceptions. Simplistic answers are NOT misconceptions.
- f (fog): how confused/uncertain do they seem? 1.0 = very confused, 0.0 = crystal clear.
  Only score f >= 0.5 if the student uses hedging language ("I think", "maybe", "I'm not sure", "umm"), asks vague questions, contradicts themselves, or seems lost. A SHORT or BRIEF answer is NOT fog — it may indicate confidence. Declarative short answers should get LOW fog.
- k (confidence): how confident do they appear? 1.0 = very confident, 0.0 = very uncertain.
  Short, direct, declarative answers indicate HIGH confidence. "Telling a computer to execute something" = high k. "I think maybe it's like..." = low k.
- c and m are somewhat inversely related but NOT strict inverses. A student can be partially correct AND hold a misconception simultaneously.
- f and k are roughly inversely related but not strict inverses.
- If the student asks a question rather than answering, score based on the quality/specificity of the question. A precise question (high k, low f) vs a vague one (low k, high f).
- If the student's message is off-topic or social ("lol", "this is cool", "ok"), return { "c": -1, "m": 0, "f": 0, "k": 0 } to signal no scoring needed.

Examples (for calibration):
- Topic: "What is code?" / Student says: "Telling a computer to execute something" → { "c": 0.7, "m": 0.0, "f": 0.1, "k": 0.8 }
- Topic: "Variables" / Student says: "I think it's like a box that holds stuff?" → { "c": 0.6, "m": 0.0, "f": 0.4, "k": 0.3 }
- Topic: "Variables" / Student says: "It's where you save the game" → { "c": 0.2, "m": 0.6, "f": 0.1, "k": 0.7 }

Return ONLY valid JSON. No explanation, no markdown, no extra text."""


def _build_scoring_prompt(topic_name: str, topic_description: str, student_message: str,
                          history: list[dict]) -> str:
    """Build the user prompt for CMFK scoring."""
    history_text = ""
    if history:
        recent = history[-6:]  # last 3 exchanges (6 messages)
        for msg in recent:
            role = "Tutor" if msg["role"] == "assistant" else "Student"
            history_text += f"- {role}: {msg['content']}\n"

    return f"""Topic: {topic_name} — {topic_description}
Student message: "{student_message}"
History:
{history_text if history_text else '(no prior history)'}

Score this student's understanding."""


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    """Clamp a value to [low, high]."""
    return max(low, min(high, value))


def _validate_cmfk(raw: dict) -> dict:
    """Validate and normalize CMFK scores."""
    c = raw.get("c", 0.5)
    m = raw.get("m", 0.0)
    f = raw.get("f", 0.5)
    k = raw.get("k", 0.5)

    # Off-topic signal
    if c == -1:
        return {"c": -1, "m": 0, "f": 0, "k": 0}

    return {
        "c": round(_clamp(float(c)), 2),
        "m": round(_clamp(float(m)), 2),
        "f": round(_clamp(float(f)), 2),
        "k": round(_clamp(float(k)), 2),
    }


async def score_cmfk(topic_name: str, topic_description: str, student_message: str,
                     history: list[dict]) -> dict:
    """Score a student message and return validated CMFK dict."""
    prompt = _build_scoring_prompt(topic_name, topic_description, student_message, history)
    try:
        raw = await generate_json(prompt, system=CMFK_SYSTEM_PROMPT)
        return _validate_cmfk(raw)
    except Exception:
        # Fallback: neutral scores if scoring fails
        return {"c": 0.5, "m": 0.0, "f": 0.5, "k": 0.5}

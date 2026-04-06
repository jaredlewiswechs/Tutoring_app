"""CMFK Router — selects teaching strategy based on CMFK scores. Pure Python, no LLM calls."""


def select_strategy(c: float, m: float, f: float, k: float) -> dict:
    """Given CMFK scores, select a teaching strategy.

    Returns a strategy dict with name, instruction, and tone.
    """
    # No scoring needed (off-topic message)
    if c == -1:
        return {
            "name": "acknowledge",
            "instruction": "Briefly acknowledge, then gently redirect back to the topic.",
            "tone": "friendly, casual",
        }

    # MISCONCEPTION DETECTED — highest priority
    if m >= 0.5:
        if k >= 0.6:
            # Confident but wrong — most dangerous state
            return {
                "name": "correct_misconception_gentle",
                "instruction": (
                    "The student has a misconception and is confident about it. "
                    "Do NOT say 'you're wrong.' Instead, validate what IS correct in their thinking, "
                    "then introduce the correct concept through a concrete example using their interests. "
                    "Use a 'what if' scenario that breaks their misconception naturally. "
                    "End with a simple check question."
                ),
                "tone": "encouraging, curious, never condescending",
            }
        else:
            # Wrong and unsure — easier to correct
            return {
                "name": "correct_misconception_direct",
                "instruction": (
                    "The student has a misconception but isn't confident about it. "
                    "Acknowledge their uncertainty positively ('Good instinct to question that!'). "
                    "Clearly explain the correct concept with an interest-themed example. "
                    "Contrast the misconception with reality side-by-side. "
                    "End with a practice problem."
                ),
                "tone": "warm, clear, encouraging",
            }

    # HIGH FOG — student is confused
    if f >= 0.5:
        return {
            "name": "simplify_and_scaffold",
            "instruction": (
                "The student is confused. Break the concept into smaller pieces. "
                "Start with the simplest possible version using a concrete, interest-themed analogy. "
                "Use step-by-step walkthrough. Number your steps. "
                "Only cover ONE sub-concept. End with 'Does that part make sense?' "
                "Do NOT move forward until fog clears."
            ),
            "tone": "patient, simple language, no jargon",
        }

    # CORRECT BUT NOT CONFIDENT
    if c >= 0.6 and k < 0.5:
        return {
            "name": "encourage_and_reinforce",
            "instruction": (
                "The student is on the right track but doesn't realize it. "
                "Explicitly confirm what they got right. Be specific: 'Yes! When you said X, that's exactly right because...' "
                "Give them a slightly harder version of the same problem using their interests. "
                "Build their confidence through success."
            ),
            "tone": "enthusiastic, affirming, energetic",
        }

    # CORRECT AND CONFIDENT — ready to advance
    if c >= 0.8 and k >= 0.6:
        return {
            "name": "advance",
            "instruction": (
                "The student has mastered this concept. "
                "Briefly affirm, then introduce the NEXT topic from the curriculum. "
                "Connect it to what they just learned: 'Now that you know X, let's see how it connects to Y.' "
                "Use an interest-themed hook to introduce the new topic. "
                "Start with an easy example of the new concept."
            ),
            "tone": "excited, forward-looking",
        }

    # PARTIAL UNDERSTANDING — most common state
    return {
        "name": "deepen",
        "instruction": (
            "The student partially understands. "
            "Identify specifically what they have right and what's missing. "
            "Provide one clear interest-themed example that fills the gap. "
            "End with a targeted practice question that tests the specific gap."
        ),
        "tone": "collaborative, like a study partner",
    }

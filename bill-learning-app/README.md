# BILL — Behavior-Informed Learning Layer

A personalized math and CS tutor powered by Gemma 4 that adapts to the student's interests and cognitive state in real time.

## What is BILL?

BILL detects when a student is confused, holds a misconception, is uncertain, or is confident — and adapts its teaching strategy accordingly. All lessons are themed around the student's personal interests (basketball, gaming, music, etc.).

The core innovation is the **CMFK Cognitive Shape Vector** — a 4-dimensional representation of student understanding:

- **C**orrectness (0–1): How correct is their understanding?
- **M**isconception (0–1): Are they holding a wrong mental model?
- **F**og (0–1): How confused/uncertain do they seem?
- **K** (Confidence) (0–1): How confident do they appear?

Every student interaction is scored as a CMFK vector by Gemma 4, and a strategy router selects the optimal teaching approach.

## Setup

### Prerequisites

- Python 3.11+
- [Ollama](https://ollama.com/) with Gemma 4

### Install Ollama & Gemma 4

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull gemma4:12b
```

### Install Python dependencies

```bash
cd bill-learning-app
pip install -r requirements.txt
```

### Run

```bash
# Terminal 1: Start Ollama (if not already running)
ollama serve

# Terminal 2: Start BILL
cd bill-learning-app
python -m uvicorn backend.app:app --reload --port 8000
```

Open http://localhost:8000 in your browser.

## Architecture

```
Student Message
    ↓
[Call 1: CMFK Scoring] → Gemma 4 → { c, m, f, k }
    ↓
[Strategy Router] → Pure Python → Teaching Strategy
    ↓
[Call 2: Teaching Response] → Gemma 4 → Personalized Response
    ↓
Frontend: Chat + CMFK Gauge + Progress
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| LLM | Gemma 4 via Ollama (local) |
| Backend | Python + FastAPI |
| Frontend | Vanilla HTML/CSS/JS |
| State | JSON files |

## Hackathon

Gemma 4 Good Hackathon — Future of Education + Main Track + Ollama Special Technology Track

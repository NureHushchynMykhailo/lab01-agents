
"""Компонент прийняття рішень: LLM як політика policy(state) -> action."""

import json
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from .errors import DecisionError, LLMUnavailableError

load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

AGENT_INSTRUCTION = """
You are the decision component of a small educational AI agent about Git
commands. You do not chat. On every call you choose exactly one action.

Available actions:
1. lookup_git_command
   Use it when verified information about a Git command is needed.
   Arguments: {"name": string}   e.g. "merge", "rebase", "cherry-pick"
2. rewrites_history
   Use it when you need to know whether a Git command rewrites existing
   commit history (matters for shared branches).
   Arguments: {"command": string}   e.g. "reset"
3. finish
   Use it when the verified observations are enough to reach the goal,
   or when the environment reported that the information does not exist.
   Arguments: {"answer": string}   final answer in Ukrainian

Return valid JSON only:
{"action": "lookup_git_command | rewrites_history | finish",
 "arguments": {...},
 "decision_summary": "one short sentence: why this action"}

Rules:
- Use only facts from VERIFIED OBSERVATIONS in the final answer.
- When several commands are mentioned, look up each one separately.
- If an observation starts with NOT_FOUND, say the information is missing;
  do not invent it.
- If an observation starts with ERROR, fix your previous decision.
- Do not repeat an action with the same arguments that is already present
  in the observations.
- decision_summary is one sentence; do not reveal hidden chain-of-thought.
"""

_client: genai.Client | None = None


def get_client() -> genai.Client:
    """Лінива ініціалізація: тести без мережі імпортують модуль без ключа."""
    global _client
    if _client is None:
        _client = genai.Client()
    return _client


def build_observation(
    goal: str,
    observations: list[str],
    step: int,
    max_steps: int,
) -> str:
    """OBSERVE: формує те, що бачить модель на поточному кроці."""
    known = "\n".join(f"- {item}" for item in observations) or "None yet."
    return (
        f"GOAL:\n{goal}\n\n"
        f"CURRENT STEP: {step} of {max_steps}\n\n"
        f"VERIFIED OBSERVATIONS:\n{known}\n\n"
        "AVAILABLE ACTIONS: lookup_git_command, rewrites_history, finish\n"
        "Choose the next action."
    )


def parse_decision(text: str | None) -> dict:
    """Перетворює текст відповіді моделі на словник або піднімає DecisionError."""
    try:
        decision = json.loads(text)
    except (json.JSONDecodeError, TypeError) as exc:
        raise DecisionError(f"invalid JSON from model: {exc}") from exc

    if not isinstance(decision, dict):
        raise DecisionError("decision must be a JSON object")

    return decision


RETRY_CODES = {429, 500, 503, 504}
LLM_ATTEMPTS = 3
LLM_PAUSE_S = 5


def get_decision(
    goal: str,
    observations: list[str],
    step: int,
    max_steps: int,
) -> dict:
    """REASON: один виклик LLM повертає одне структуроване рішення."""
    prompt = build_observation(goal, observations, step, max_steps)

    for attempt in range(1, LLM_ATTEMPTS + 1):
        try:
            response = get_client().models.generate_content(
                model=MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=AGENT_INSTRUCTION,
                    response_mime_type="application/json",
                ),
            )
            decision = parse_decision(response.text)
            decision["_attempts"] = attempt
            return decision

        except genai_errors.APIError as exc:
            code = getattr(exc, "code", None)

            if code in RETRY_CODES and attempt < LLM_ATTEMPTS:
                time.sleep(LLM_PAUSE_S * attempt)
                continue

            raise LLMUnavailableError(
                f"API error {code}: {exc}"
            ) from exc

"""Sends the material to an AI model and gets back data that matches the schemas.

Choose the service with LLM_PROVIDER in .env: "openrouter" (free models, the default) or "claude".
"""
import json
import os
from typing import Type

import anthropic
import openai
from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError

from credit_assistant import audit
from credit_assistant.schemas import AlertReport, CreditMemo, Summary

load_dotenv()
PROVIDER = os.getenv("LLM_PROVIDER", "openrouter").strip().lower()
if PROVIDER == "claude":
    MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-5-5")
else:
    MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free")

SYSTEM_PROMPT = """You assist credit analysts with underwriting. You prepare drafts that an \
analyst reviews and decides on; you don't make credit decisions yourself.

Base every statement on the material provided. For facts and risks from the document, cite the \
page using its [Page N] markers and quote a short supporting passage; use page 0 when the source \
has no page markers. When information an analyst would need is missing or unclear, say so \
rather than filling the gap.

Financial figures and ratios, when provided, were calculated in code. Use those values as given \
and explain what they mean for repayment capacity; don't recalculate them or compute new figures.

Set confidence to low when the material is thin, inconsistent or hard to read, and say why."""

OUTPUTS = {
    "Summary": (
        Summary,
        "Summarize the key facts about this borrower and the main credit risk factors.",
    ),
    "Credit memo": (
        CreditMemo,
        "Draft a credit memo for this borrower: an overview, financial analysis, key risks, "
        "mitigants, and a recommendation with its rationale and any conditions.",
    ),
    "Alert report": (
        AlertReport,
        "List early-warning signals that this borrower's credit quality may be weakening, such "
        "as falling coverage, rising leverage, covenant pressure, late payments, liquidity "
        "strain, customer concentration or adverse events. For each, give a severity, the "
        "evidence and a suggested action for the analyst. Return an empty list if there are none.",
    ),
}


class GenerationError(Exception):
    """Raised when the model can't produce a usable output."""


def build_prompt(output_type: str, document_text: str, financials_text: str) -> str:
    parts = []
    if document_text:
        parts.append(f"<document>\n{document_text}\n</document>")
    if financials_text:
        parts.append(f"<financials>\n{financials_text}\n</financials>")
    parts.append(OUTPUTS[output_type][1])
    return "\n\n".join(parts)


def generate(output_type: str, document_text: str, financials_text: str) -> BaseModel:
    schema = OUTPUTS[output_type][0]
    prompt = build_prompt(output_type, document_text, financials_text)
    if PROVIDER == "claude":
        result = _ask_claude(prompt, schema)
    else:
        result = _ask_openrouter(prompt, schema)
    audit.log_generation(output_type, f"{PROVIDER}:{MODEL}", prompt, result.model_dump())
    return result


def _ask_openrouter(prompt: str, schema: Type[BaseModel]) -> BaseModel:
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise GenerationError(
            "No OpenRouter API key found. Paste it after OPENROUTER_API_KEY= in the .env file, "
            "save, and restart the app."
        )
    client = openai.OpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)
    json_schema = schema.model_json_schema()
    # The schema also goes in the prompt, because not every free model honours response_format.
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": f"{prompt}\n\nReply with only a JSON object matching this JSON schema, "
            f"and no other text:\n{json.dumps(json_schema)}",
        },
    ]

    # Free models sometimes return malformed JSON, so show them the error and retry once.
    for _ in range(2):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            response_format={
                "type": "json_schema",
                "json_schema": {"name": schema.__name__, "schema": json_schema},
            },
        )
        if not response.choices:
            raise GenerationError("The model returned no answer. Please try again.")
        text = response.choices[0].message.content or ""
        try:
            return schema.model_validate_json(extract_json(text))
        except ValidationError as error:
            messages.append({"role": "assistant", "content": text})
            messages.append(
                {
                    "role": "user",
                    "content": f"That doesn't match the schema:\n{error}\n"
                    "Reply with the corrected JSON object only.",
                }
            )
    raise GenerationError(
        "The model's answer wasn't in the expected format. Try again, or set a different "
        "OPENROUTER_MODEL in .env."
    )


def extract_json(text: str) -> str:
    """Take the JSON object out of a reply, ignoring any text or ``` fences around it."""
    start, end = text.find("{"), text.rfind("}")
    return text[start : end + 1] if start != -1 and end > start else text


def _ask_claude(prompt: str, schema: Type[BaseModel]) -> BaseModel:
    response = anthropic.Anthropic().messages.parse(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
        output_format=schema,
        # Credit analysis rewards careful reading; this model's default effort is "medium".
        output_config={"effort": "high"},
        # If a safety check declines the request, the API retries it on another model.
        extra_body={"fallbacks": "default"},
        extra_headers={"anthropic-beta": "server-side-fallback-2026-07-01"},
    )
    if response.stop_reason == "refusal":
        raise GenerationError("Claude declined this request.")
    if response.stop_reason == "max_tokens":
        raise GenerationError("The output was too long and got cut off. Try a shorter document.")
    return response.parsed_output

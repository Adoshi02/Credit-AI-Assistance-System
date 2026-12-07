"""Turns an output into readable sections, for showing in the app and downloading as Word."""
import io
from typing import List, Tuple

import docx
from pydantic import BaseModel

DRAFT_NOTICE = "DRAFT generated with AI assistance. Requires review by a credit analyst."

Section = Tuple[str, List[str]]


def _label(field_name: str) -> str:
    return field_name.replace("_", " ").capitalize()


def _item_text(item) -> str:
    """One line for a list item: its first field leads, the rest follow as 'Label: value'."""
    if not isinstance(item, BaseModel):
        return str(item)
    parts, sources = [], []
    for index, (name, value) in enumerate(item):
        if name == "citations":
            sources = [f'p. {c.page}: "{c.quote}"' for c in value]
        elif index == 0:
            parts.append(str(value))
        else:
            parts.append(f"{_label(name)}: {value}")
    if sources:
        parts.append("Sources: " + "; ".join(sources))
    return " | ".join(parts)


def to_sections(result: BaseModel) -> List[Section]:
    sections = []
    for name, value in result:
        lines = [_item_text(v) for v in value] if isinstance(value, list) else [str(value)]
        sections.append((_label(name), lines or ["None"]))
    return sections


def to_markdown(result: BaseModel) -> str:
    blocks = []
    for (name, value), (heading, lines) in zip(result, to_sections(result)):
        if isinstance(value, list):
            blocks.append(f"**{heading}**\n" + "\n".join(f"- {line}" for line in lines))
        else:
            blocks.append(f"**{heading}:** {lines[0]}")
    return "\n\n".join(blocks)


def to_docx(result: BaseModel, title: str) -> bytes:
    document = docx.Document()
    document.add_heading(title, level=0)
    document.add_paragraph(DRAFT_NOTICE).runs[0].italic = True
    for (name, value), (heading, lines) in zip(result, to_sections(result)):
        document.add_heading(heading, level=2)
        for line in lines:
            document.add_paragraph(line, style="List Bullet" if isinstance(value, list) else None)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()

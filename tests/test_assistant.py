from pathlib import Path

import pytest

from credit_assistant import export, financials, llm, parsing
from credit_assistant.schemas import Citation, Risk, Summary

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


def load_sample_financials():
    path = SAMPLES / "sample_financials.csv"
    return financials.load_financials(path.name, path.read_bytes())


def test_ratios_are_calculated_from_reported_figures():
    ratios = financials.compute_ratios(load_sample_financials())
    first = ratios.iloc[0]

    assert first["dscr"] == round(7_230_000 / (1_150_000 + 2_400_000), 2)
    assert first["debt_to_ebitda"] == round(21_500_000 / 7_230_000, 2)
    assert first["current_ratio"] == round(14_800_000 / 9_100_000, 2)


def test_missing_columns_are_reported_by_name():
    with pytest.raises(ValueError, match="ebitda"):
        financials.load_financials("bad.csv", b"year,revenue\n2025,100\n")


def test_text_files_are_read_and_unknown_types_rejected():
    assert parsing.extract_text("notes.txt", b"hello") == "hello"
    with pytest.raises(ValueError):
        parsing.extract_text("sheet.xls", b"")


def test_json_is_extracted_from_surrounding_text():
    reply = 'Here is the result:\n```json\n{"a": {"b": 1}}\n```'
    assert llm.extract_json(reply) == '{"a": {"b": 1}}'


def test_outputs_render_to_markdown_and_word():
    summary = Summary(
        borrower_name="Riverbend Foods Ltd",
        document_type="loan application",
        key_facts=[],
        risk_factors=[
            Risk(
                risk="Customer concentration",
                severity="high",
                explanation="One customer is 38% of revenue.",
                citations=[Citation(page=2, quote="accounted for 38% of revenue")],
            )
        ],
        confidence="medium",
        confidence_reason="Single document.",
    )

    markdown = export.to_markdown(summary)
    assert "Customer concentration" in markdown
    assert 'p. 2: "accounted for 38% of revenue"' in markdown
    assert export.to_docx(summary, "Summary").startswith(b"PK")  # .docx files are zip archives

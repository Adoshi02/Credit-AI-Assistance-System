"""Validation functions for quarterly financial statements.

Returns structured validation errors instead of raising exceptions.
"""
from datetime import date
from typing import List, Optional, Literal

from pydantic import BaseModel, Field

from .financial_statements import (
    QuarterlyFinancialStatement,
    QuarterlyFinancialStatements,
    StatementSection,
    LineItem,
)


class ValidationError(BaseModel):
    """Structured validation error with context for debugging and display."""
    code: str = Field(description="Machine-readable error code")
    message: str = Field(description="Human-readable description")
    severity: Literal["low", "medium", "high", "critical"] = Field(
        description="Severity level"
    )
    location: str = Field(description="Dot-path to the field, e.g., 'balance_sheet.assets.current_assets'")
    expected: Optional[float] = Field(default=None, description="Expected value")
    actual: Optional[float] = Field(default=None, description="Actual value")
    period_end: Optional[date] = Field(default=None, description="Quarter end date this error relates to")
    statement_index: Optional[int] = Field(default=None, description="Index in the statements list")


# Type alias for clarity
Severity = Literal["low", "medium", "high", "critical"]

# Tolerance for balance sheet identity check (0.5%)
BALANCE_SHEET_TOLERANCE = 0.005
# Tolerance for subtotal checks (0.01% - stricter since these should match exactly in source)
SUBTOTAL_TOLERANCE = 0.0001


def _make_error(
    code: str,
    message: str,
    severity: Severity,
    location: str,
    expected: Optional[float] = None,
    actual: Optional[float] = None,
    period_end: Optional[date] = None,
    statement_index: Optional[int] = None,
) -> ValidationError:
    """Helper to create a ValidationError."""
    return ValidationError(
        code=code,
        message=message,
        severity=severity,
        location=location,
        expected=expected,
        actual=actual,
        period_end=period_end,
        statement_index=statement_index,
    )
def _check_subtotals_recursive(
    section: StatementSection,
    path: str,
    period_end: date,
    statement_index: int,
    errors: List[ValidationError],
) -> None:
    """Recursively validate that section subtotals equal sum of line items."""
    computed = sum(item.sum_children() for item in section.line_items)
    explicit = section.subtotal

    if explicit is not None:
        diff = abs(explicit - computed)
        tolerance = abs(explicit) * SUBTOTAL_TOLERANCE if explicit != 0 else SUBTOTAL_TOLERANCE
        if diff > tolerance:
            errors.append(_make_error(
                code="SUBTOTAL_MISMATCH",
                message=f"Section '{section.label}' explicit subtotal ({explicit:,.2f}) \u2260 sum of line items ({computed:,.2f}) \u2014 difference {diff:,.2f} exceeds tolerance",
                severity="high",
                location=f"{path}.subtotal",
                expected=explicit,
                actual=computed,
                period_end=period_end,
                statement_index=statement_index,
            ))

    for item in section.line_items:
        if item.children:
            child_sum = item.sum_children()
            diff = abs(item.value - child_sum)
            tolerance = abs(item.value) * SUBTOTAL_TOLERANCE if item.value != 0 else SUBTOTAL_TOLERANCE
            if diff > tolerance:
                errors.append(_make_error(
                    code="LINE_ITEM_SUBTOTAL_MISMATCH",
                    message=f"Line item '{item.label}' value ({item.value:,.2f}) \u2260 sum of children ({child_sum:,.2f})",
                    severity="medium",
                    location=f"{path}.line_items[{section.line_items.index(item)}]",
                    expected=item.value,
                    actual=child_sum,
                    period_end=period_end,
                    statement_index=statement_index,
                ))
            _check_subtotals_recursive(
                StatementSection(label=item.label, line_items=item.children, subtotal=item.value),
                f"{path}.line_items[{section.line_items.index(item)}]",
                period_end,
                statement_index,
                errors,
            )
def validate_balance_sheet_identity(
    statement: QuarterlyFinancialStatement,
    statement_index: int,
) -> List[ValidationError]:
    """Validate assets ≈ liabilities + equity (tolerance 0.5%)."""
    errors = []
    bs = statement.balance_sheet

    total_assets = bs.assets.computed_subtotal()
    total_liabilities = bs.liabilities.computed_subtotal()
    total_equity = bs.equity.computed_subtotal()
    liabilities_plus_equity = total_liabilities + total_equity

    diff = abs(total_assets - liabilities_plus_equity)
    tolerance = abs(total_assets) * BALANCE_SHEET_TOLERANCE if total_assets != 0 else BALANCE_SHEET_TOLERANCE

    if diff > tolerance:
        pct_diff = (diff / abs(total_assets) * 100) if total_assets != 0 else float('inf')
        errors.append(_make_error(
            code="BALANCE_SHEET_IMBALANCE",
            message=f"Assets ({total_assets:,.2f}) ≠ Liabilities + Equity ({liabilities_plus_equity:,.2f}) — difference {diff:,.2f} ({pct_diff:.2f}% exceeds {BALANCE_SHEET_TOLERANCE*100:.1f}% tolerance)",
            severity="critical",
            location="balance_sheet",
            expected=liabilities_plus_equity,
            actual=total_assets,
            period_end=statement.period_end,
            statement_index=statement_index,
        ))

    return errors
def validate_subtotals(
    statement: QuarterlyFinancialStatement,
    statement_index: int,
) -> List[ValidationError]:
    """Validate all section subtotals equal sum of their line items."""
    errors = []

    sections = [
        ("income_statement.revenue", statement.income_statement.revenue),
        ("income_statement.cost_of_goods_sold", statement.income_statement.cost_of_goods_sold),
        ("income_statement.operating_expenses", statement.income_statement.operating_expenses),
        ("income_statement.other_income_expense", statement.income_statement.other_income_expense),
        ("balance_sheet.assets", statement.balance_sheet.assets),
        ("balance_sheet.liabilities", statement.balance_sheet.liabilities),
        ("balance_sheet.equity", statement.balance_sheet.equity),
        ("cash_flow_statement.operating", statement.cash_flow_statement.operating),
        ("cash_flow_statement.investing", statement.cash_flow_statement.investing),
        ("cash_flow_statement.financing", statement.cash_flow_statement.financing),
    ]

    for path, section in sections:
        _check_subtotals_recursive(section, path, statement.period_end, statement_index, errors)

    return errors


def validate_cross_quarter_continuity(
    statements: List[QuarterlyFinancialStatement],
) -> List[ValidationError]:
    """Validate each quarter's opening balances equal prior quarter's closing balances."""
    errors = []

    if len(statements) < 2:
        return errors

    sorted_statements = sorted(statements, key=lambda s: s.period_end)

    for i in range(1, len(sorted_statements)):
        prior = sorted_statements[i - 1]
        current = sorted_statements[i]

        if abs(current.cash_flow_statement.cash_beginning - prior.cash_flow_statement.cash_end) > SUBTOTAL_TOLERANCE:
            errors.append(_make_error(
                code="CASH_FLOW_OPENING_CLOSING_MISMATCH",
                message=f"Quarter {current.period_end} cash_beginning ({current.cash_flow_statement.cash_beginning:,.2f}) ≠ prior quarter {prior.period_end} cash_end ({prior.cash_flow_statement.cash_end:,.2f})",
                severity="high",
                location="cash_flow_statement.cash_beginning",
                expected=prior.cash_flow_statement.cash_end,
                actual=current.cash_flow_statement.cash_beginning,
                period_end=current.period_end,
                statement_index=i,
            ))

    return errors


def validate_statements(
    statements: QuarterlyFinancialStatements,
) -> List[ValidationError]:
    """Run all validations on a collection of quarterly statements."""
    all_errors = []
    sorted_statements = statements.sorted_by_period()

    for idx, statement in enumerate(sorted_statements):
        all_errors.extend(validate_balance_sheet_identity(statement, idx))
        all_errors.extend(validate_subtotals(statement, idx))

    all_errors.extend(validate_cross_quarter_continuity(sorted_statements))

    return all_errors


from credit_assistant import QuarterlyFinancialStatement, LineItem, StatementSection



"""Canonical schema for quarterly financial statements (income statement, balance sheet, cash flow)."""
from datetime import date
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


Confidence = Literal["low", "medium", "high"]
CurrencyCode = str  # ISO 4217, e.g., "USD", "EUR", "GBP"


class LineItem(BaseModel):
    """A single line item in a financial statement section."""
    label: str = Field(description="Human-readable label, e.g., 'Cash and Cash Equivalents'")
    value: float = Field(description="Monetary value in the statement's currency")
    children: List["LineItem"] = Field(
        default_factory=list,
        description="Nested child line items (for subtotals with breakdown)"
    )

    def sum_children(self) -> float:
        """Return the sum of all descendant leaf values."""
        if not self.children:
            return self.value
        return sum(child.sum_children() for child in self.children)

    def all_leaves(self) -> List["LineItem"]:
        """Return all leaf nodes (items without children)."""
        if not self.children:
            return [self]
        leaves = []
        for child in self.children:
            leaves.extend(child.all_leaves())
        return leaves


class StatementSection(BaseModel):
    """A section of a financial statement (e.g., Current Assets, Operating Expenses)."""
    label: str = Field(description="Section name, e.g., 'Current Assets'")
    line_items: List[LineItem] = Field(default_factory=list)
    subtotal: Optional[float] = Field(
        default=None,
        description="Explicit subtotal value; if None, computed from line_items"
    )

    def computed_subtotal(self) -> float:
        """Return the subtotal, preferring explicit value over computed."""
        if self.subtotal is not None:
            return self.subtotal
        return sum(item.sum_children() for item in self.line_items)


class IncomeStatement(BaseModel):
    """Income Statement (Profit & Loss) for a quarter."""
    revenue: StatementSection = Field(description="Revenue section")
    cost_of_goods_sold: StatementSection = Field(default_factory=StatementSection, description="COGS section")
    gross_profit: Optional[float] = Field(default=None, description="Gross profit (revenue - COGS)")
    operating_expenses: StatementSection = Field(default_factory=StatementSection, description="Operating expenses")
    operating_income: Optional[float] = Field(default=None, description="Operating income")
    other_income_expense: StatementSection = Field(default_factory=StatementSection, description="Other income/expense")
    net_income: float = Field(description="Net income for the period")


class BalanceSheet(BaseModel):
    """Balance Sheet for a quarter."""
    assets: StatementSection = Field(description="Total assets section")
    liabilities: StatementSection = Field(description="Total liabilities section")
    equity: StatementSection = Field(description="Total equity section")


class CashFlowStatement(BaseModel):
    """Cash Flow Statement for a quarter."""
    operating: StatementSection = Field(description="Cash from operating activities")
    investing: StatementSection = Field(description="Cash from investing activities")
    financing: StatementSection = Field(description="Cash from financing activities")
    net_change_in_cash: float = Field(description="Net change in cash for the period")
    cash_beginning: float = Field(description="Cash at beginning of period")
    cash_end: float = Field(description="Cash at end of period")


class QuarterlyFinancialStatement(BaseModel):
    """Complete quarterly financial statement for a single period."""
    period_end: date = Field(description="Quarter end date (e.g., 2024-03-31)")
    filing_date: date = Field(description="Date the statement was filed/published")
    currency: CurrencyCode = Field(description="ISO 4217 currency code, e.g., 'USD'")
    source_document: str = Field(description="Identifier of source document (filename, accession number, etc.)")
    confidence: Confidence = Field(description="Confidence in data accuracy")
    
    income_statement: IncomeStatement
    balance_sheet: BalanceSheet
    cash_flow_statement: CashFlowStatement

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v: str) -> str:
        """Basic ISO 4217 format validation (3 uppercase letters)."""
        v = v.strip().upper()
        if len(v) != 3 or not v.isalpha():
            raise ValueError(f"Currency must be a 3-letter ISO 4217 code, got '{v}'")
        return v


class QuarterlyFinancialStatements(BaseModel):
    """Collection of quarterly statements for cross-period validation."""
    statements: List[QuarterlyFinancialStatement] = Field(
        default_factory=list,
        description="Quarterly statements in chronological order (oldest first)"
    )

    def sorted_by_period(self) -> List[QuarterlyFinancialStatement]:
        """Return statements sorted by period_end."""
        return sorted(self.statements, key=lambda s: s.period_end)


# Rebuild LineItem to resolve forward reference
LineItem.model_rebuild()

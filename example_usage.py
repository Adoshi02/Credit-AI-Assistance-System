"""Simple example usage of the financial_statements models."""
from datetime import date
from credit_assistant.financial_statements import (
    LineItem,
    StatementSection,
    IncomeStatement,
    BalanceSheet,
    CashFlowStatement,
    QuarterlyFinancialStatement,
)

# Create simple line items
revenue = StatementSection(
    label="Revenue",
    line_items=[
        LineItem(label="Product Revenue", value=15_000_000),
        LineItem(label="Service Revenue", value=5_000_000),
    ],
)

cogs = StatementSection(
    label="COGS",
    line_items=[
        LineItem(label="Direct Materials", value=6_000_000),
        LineItem(label="Direct Labor", value=2_000_000),
    ],
)

income_stmt = IncomeStatement(
    revenue=revenue,
    cost_of_goods_sold=cogs,
    gross_profit=12_000_000,
    operating_expenses=StatementSection(label="OpEx", line_items=[]),
    operating_income=10_000_000,
    other_income_expense=StatementSection(label="Other", line_items=[]),
    net_income=8_000_000,
)

balance_sheet = BalanceSheet(
    assets=StatementSection(label="Assets", line_items=[
        LineItem(label="Total Assets", value=20_000_000),
    ]),
    liabilities=StatementSection(label="Liabilities", line_items=[
        LineItem(label="Total Liabilities", value=8_000_000),
    ]),
    equity=StatementSection(label="Equity", line_items=[
        LineItem(label="Total Equity", value=12_000_000),
    ]),
)

cash_flow = CashFlowStatement(
    operating=StatementSection(label="Operating", line_items=[
        LineItem(label="Net Income", value=8_000_000),
    ]),
    investing=StatementSection(label="Investing", line_items=[]),
    financing=StatementSection(label="Financing", line_items=[]),
    net_change_in_cash=2_000_000,
    cash_beginning=5_000_000,
    cash_end=7_000_000,
)

# Create quarterly statement
q1 = QuarterlyFinancialStatement(
    period_end=date(2024, 3, 31),
    filing_date=date(2024, 4, 30),
    currency="USD",
    source_document="10-Q_2024_Q1",
    confidence="high",
    income_statement=income_stmt,
    balance_sheet=balance_sheet,
    cash_flow_statement=cash_flow,
)

# Output
print("JSON Output:")
print(q1.model_dump_json(indent=2))
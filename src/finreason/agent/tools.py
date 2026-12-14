"""Pure tool functions exposed over MCP (kept separate so they are unit-testable)."""

from __future__ import annotations

from finreason.agent.calculator import calculate


def calculator(expression: str) -> str:
    """Evaluates an arithmetic expression safely and returns the result as text.

    Args:
        expression: Plain-number arithmetic, e.g. ``"(1215000 - 1200000) * 1.04"``.

    Returns:
        The result rounded to 6 decimals, or an ``ERROR: ...`` message.
    """
    try:
        return f"{round(calculate(expression), 6):.6f}".rstrip("0").rstrip(".")
    except (ValueError, TypeError, OverflowError) as e:
        return f"ERROR: {e}"


def gst_split(taxable_value: float, rate_percent: float, inter_state: bool) -> dict[str, float]:
    """Splits GST on a taxable value into CGST/SGST (intra-state) or IGST (inter-state).

    Args:
        taxable_value: Value of supply in rupees.
        rate_percent: Total GST rate in percent (e.g. 18).
        inter_state: True for inter-state supply.

    Returns:
        Amounts for cgst, sgst, igst, total_tax and invoice_total.
    """
    tax = taxable_value * rate_percent / 100
    half = 0.0 if inter_state else tax / 2
    return {
        "cgst": round(half, 2),
        "sgst": round(half, 2),
        "igst": round(tax if inter_state else 0.0, 2),
        "total_tax": round(tax, 2),
        "invoice_total": round(taxable_value + tax, 2),
    }

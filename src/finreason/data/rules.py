"""Frozen Indian tax rules used by the IndiaFinBench templates.

Every rate, slab and threshold here is pinned to ``AS_OF`` and cites the
official source it was checked against. Templates must take rates from this
module only, so a rule change is a one-file diff plus a new ``RULE_VERSION``.

Scope: FY 2025-26 (AY 2026-27) under the Income-tax Act, 1961 as amended by
the Finance Act, 2025, and GST rates after the 56th GST Council decisions
(effective 22 September 2025). The Income-tax Act, 2025 (in force from
1 April 2026) renumbers sections and is not modelled.
"""

from __future__ import annotations

AS_OF = "2025-09-22"
RULE_VERSION = "in-fy2025-26.gst-2025-09-22.v1"

SOURCES = {
    "income_tax_slabs": "https://www.incometaxindia.gov.in/w/tax-rates%E2%80%8B",
    "income_tax_computation": "https://www.incometaxindia.gov.in/w/computation-of-tax-for-individual-1",
    "tds_thresholds": "https://incometaxindia.gov.in/Documents/Left%20Menu/Threshold_limits_tax_deductor.htm",
    "budget_2025_brief": "https://www.incometaxindia.gov.in/w/brief-on-budget",
    "gst_rates_pib": "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2168426",
    "gst_notification_9_2025": "https://taxinformation.cbic.gov.in/view-pdf/1010436/ENG/Notifications",
    "cgst_act": "https://cbic-gst.gov.in/gst-acts.html",
    "ind_as": "https://www.mca.gov.in/content/mca/global/en/acts-rules/ebooks/accounting-standards.html",
    "formula": "",
    "it_depreciation_rules": "https://incometaxindia.gov.in/Pages/rules/income-tax-rules-1962.aspx",
}

# --- Income tax: individuals below 60, FY 2025-26 -----------------------------
# Slabs are (upper bound of band, rate). Source: SOURCES["income_tax_slabs"].
NEW_REGIME_SLABS: list[tuple[float, float]] = [
    (400_000, 0.00),
    (800_000, 0.05),
    (1_200_000, 0.10),
    (1_600_000, 0.15),
    (2_000_000, 0.20),
    (2_400_000, 0.25),
    (float("inf"), 0.30),
]
OLD_REGIME_SLABS: list[tuple[float, float]] = [
    (250_000, 0.00),
    (500_000, 0.05),
    (1_000_000, 0.20),
    (float("inf"), 0.30),
]
NEW_REGIME_STD_DEDUCTION = 75_000
OLD_REGIME_STD_DEDUCTION = 50_000
NEW_REGIME_87A_LIMIT = 1_200_000
NEW_REGIME_87A_MAX = 60_000
OLD_REGIME_87A_LIMIT = 500_000
OLD_REGIME_87A_MAX = 12_500
CESS_RATE = 0.04
SEC_80C_CAP = 150_000
SEC_80D_SELF_CAP = 25_000

# --- TDS (Income-tax Act 1961, as amended by Finance Act 2025) -----------------
# Thresholds are per financial year unless noted. Sources: SOURCES["tds_thresholds"], SOURCES["budget_2025_brief"].
TDS_194C_SINGLE = 30_000
TDS_194C_AGGREGATE = 100_000
TDS_194C_RATE_IND_HUF = 0.01
TDS_194C_RATE_OTHERS = 0.02
TDS_194J_THRESHOLD = 50_000
TDS_194J_PROFESSIONAL_RATE = 0.10
TDS_194I_MONTHLY_THRESHOLD = 50_000
TDS_194I_LAND_BUILDING_RATE = 0.10
TDS_194I_PLANT_RATE = 0.02
TDS_194H_THRESHOLD = 20_000
TDS_194H_RATE = 0.02
TDS_194A_OTHER_THRESHOLD = 10_000
TDS_194A_RATE = 0.10

# --- GST (CGST Act 2017; rates per Notification 9/2025-CT(Rate)) ---------------
GST_SLABS = [0.05, 0.18, 0.40]
GST_RCM_LEGAL_SERVICES_RATE = 0.18

# --- Income-tax depreciation (Rule 5, Appendix I) ------------------------------
IT_HALF_RATE_DAYS = 180


def slab_tax(income: float, slabs: list[tuple[float, float]]) -> float:
    """Computes tax on ``income`` under a progressive slab schedule.

    Args:
        income: Taxable income in rupees.
        slabs: (upper bound, marginal rate) pairs in ascending order.

    Returns:
        Tax before rebate and cess.
    """
    tax, lower = 0.0, 0.0
    for upper, rate in slabs:
        if income <= lower:
            break
        tax += (min(income, upper) - lower) * rate
        lower = upper
    return tax


def income_tax(taxable_income: float, regime: str) -> float:
    """Total income tax (after section 87A rebate, plus 4% cess) for FY 2025-26.

    Applies new-regime marginal relief on the rebate: tax cannot exceed the
    income above the rebate limit. Surcharge is out of scope (templates keep
    income below Rs 50 lakh).

    Args:
        taxable_income: Income after all deductions.
        regime: ``"new"`` or ``"old"``.

    Returns:
        Tax payable including cess, unrounded.
    """
    if regime == "new":
        tax = slab_tax(taxable_income, NEW_REGIME_SLABS)
        if taxable_income <= NEW_REGIME_87A_LIMIT:
            tax = max(0.0, tax - NEW_REGIME_87A_MAX)
        else:
            tax = min(tax, taxable_income - NEW_REGIME_87A_LIMIT)
    elif regime == "old":
        tax = slab_tax(taxable_income, OLD_REGIME_SLABS)
        if taxable_income <= OLD_REGIME_87A_LIMIT:
            tax = max(0.0, tax - OLD_REGIME_87A_MAX)
    else:
        raise ValueError(f"unknown regime: {regime}")
    return tax * (1 + CESS_RATE)

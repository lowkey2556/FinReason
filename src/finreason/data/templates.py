"""Question templates for IndiaFinBench.

Each template samples parameters, renders a question (with randomized names
and table layouts) and computes the gold answer from the parameters alone, so
``scripts/validate_dataset.py`` can recompute every answer.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any

from finreason.data import rules as R

Params = dict[str, Any]

COMPANIES = [
    "Aarav Textiles Pvt Ltd",
    "Kaveri Agro Foods",
    "Lotus Pharma Ltd",
    "Sahyadri Logistics",
    "Nilgiri Tea Traders",
    "Ganga Steel Works",
    "Meghna Electronics",
    "Vindhya Cement Ltd",
    "Indus Software Services",
    "Tapti Chemicals",
    "Saraswati Publishers",
    "Konark Motors",
    "Deccan Dairy Co-op",
    "Malabar Spices Exports",
    "Narmada Infra Projects",
    "Hampi Handicrafts",
]
PEOPLE = [
    "Ananya Iyer",
    "Rohit Sharma",
    "Priya Nair",
    "Vikram Rao",
    "Meera Joshi",
    "Arjun Mehta",
    "Kavya Reddy",
    "Siddharth Das",
    "Nisha Kulkarni",
    "Rahul Banerjee",
    "Divya Menon",
    "Karan Gupta",
]
STATES = ["Maharashtra", "Karnataka", "Tamil Nadu", "Gujarat", "Kerala", "Telangana", "West Bengal", "Punjab"]


def inr(x: float) -> str:
    """Formats a rupee amount with Indian digit grouping (e.g. 12,34,567)."""
    neg, x = x < 0, abs(x)
    whole, frac = f"{x:.2f}".split(".")
    head, tail = whole[:-3], whole[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    body = ",".join([*groups, tail]) if groups else tail
    return ("-" if neg else "") + "Rs " + body + ("" if frac == "00" else "." + frac)


def _fmt(v: float | str) -> str:
    return inr(v) if isinstance(v, (int, float)) else v


def render_table(rows: list[tuple[str, float | str]], rng: random.Random, header: tuple[str, str]) -> str:
    """Renders key/value rows in one of three layouts, in shuffled order."""
    rows = rows[:]
    rng.shuffle(rows)
    style = rng.choice(["markdown", "csv", "lines"])
    if style == "markdown":
        out = [f"| {header[0]} | {header[1]} |", "|---|---|"]
        out += [f"| {k} | {_fmt(v)} |" for k, v in rows]
    elif style == "csv":
        out = [f"{header[0]},{header[1]}"] + [f'{k},"{_fmt(v)}"' for k, v in rows]
    else:
        out = [f"{k}: {_fmt(v)}" for k, v in rows]
    return "\n".join(out)


@dataclass(frozen=True)
class Template:
    """A parameterized question family with a programmatic solver."""

    name: str
    category: str
    difficulty: str
    unit: str
    tolerance: float
    source_key: str
    sample: Callable[[random.Random], Params]
    render: Callable[[Params, random.Random], tuple[str, str]]
    solve: Callable[[Params], float]


TEMPLATES: dict[str, Template] = {}

_TRACE: ContextVar[list[dict[str, Any]] | None] = ContextVar("finreason_trace", default=None)


def step(text: str, value: float) -> float:
    """Records one worked-solution step while a solver runs and returns ``value`` unchanged."""
    trace = _TRACE.get()
    if trace is not None:
        trace.append({"text": text, "value": round(value, 4)})
    return value


def worked_solution(name: str, params: Params) -> list[dict[str, Any]]:
    """Runs template ``name``'s own solver and returns the steps it recorded, ending at the answer."""
    token = _TRACE.set([])
    try:
        answer = TEMPLATES[name].solve(params)
        steps = _TRACE.get() or []
    finally:
        _TRACE.reset(token)
    if not steps or steps[-1]["value"] != round(answer, 4):
        steps.append({"text": "Answer", "value": round(answer, 4)})
    return steps


def template(name: str, category: str, difficulty: str, unit: str, source_key: str, tolerance: float = 0.005):
    """Registers a class-free template from three functions named in a namespace."""

    def wrap(ns: type) -> type:
        TEMPLATES[name] = Template(name, category, difficulty, unit, tolerance, source_key, ns.sample, ns.render, ns.solve)
        return ns

    return wrap


def slab_rules(slabs: list[tuple[float, float]]) -> str:
    """Renders a slab schedule from the rule constants, e.g. 'up to Rs 4,00,000: nil; ...; above Rs 24,00,000: 30%'."""
    parts, lower = [], 0.0
    for upper, rate in slabs:
        rate_s = "nil" if rate == 0 else f"{rate:.0%}"
        if upper == float("inf"):
            parts.append(f"above {inr(lower)}: {rate_s}")
        elif lower == 0:
            parts.append(f"up to {inr(upper)}: {rate_s}")
        else:
            parts.append(f"{inr(lower)} to {inr(upper)}: {rate_s}")
        lower = upper
    return "; ".join(parts)


def new_regime_rules() -> str:
    """The FY 2025-26 new-regime rules, stated in the item so it tests applying them, not recalling them."""
    return (
        f"New regime rules (FY 2025-26): standard deduction {inr(R.NEW_REGIME_STD_DEDUCTION)}; slabs on taxable income: "
        f"{slab_rules(R.NEW_REGIME_SLABS)}. Section 87A: if taxable income is at most {inr(R.NEW_REGIME_87A_LIMIT)}, "
        f"tax is reduced by up to {inr(R.NEW_REGIME_87A_MAX)}; above that, marginal relief caps the tax at the income above "
        f"{inr(R.NEW_REGIME_87A_LIMIT)}. Then add {R.CESS_RATE:.0%} health and education cess."
    )


def old_regime_rules() -> str:
    """The FY 2025-26 old-regime rules (individual below 60)."""
    return (
        f"Old regime rules (FY 2025-26, below 60): standard deduction {inr(R.OLD_REGIME_STD_DEDUCTION)}; slabs on taxable income: "
        f"{slab_rules(R.OLD_REGIME_SLABS)}. Section 87A: if taxable income is at most {inr(R.OLD_REGIME_87A_LIMIT)}, "
        f"tax is reduced by up to {inr(R.OLD_REGIME_87A_MAX)}. Then add {R.CESS_RATE:.0%} health and education cess."
    )


def money(rng: random.Random, lo: int, hi: int, step: int = 100) -> int:
    """Random rupee amount in [lo, hi] rounded to ``step``."""
    return rng.randrange(lo // step, hi // step + 1) * step


# ============================== GST computation ==============================
@template("gst_split", "gst_computation", "easy", "INR", "gst_rates_pib")
class GstSplit:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        return {
            "value": money(rng, 5_000, 2_000_000),
            "rate": rng.choice(R.GST_SLABS),
            "inter": rng.random() < 0.5,
            "ask": rng.choice(["cgst", "igst_or_total", "invoice_total"]),
            "seller": rng.choice(COMPANIES),
            "s1": rng.choice(STATES),
            "s2": rng.choice(STATES),
        }

    @staticmethod
    def solve(p: Params) -> float:
        tax = step(f"GST = taxable value {inr(p['value'])} x {p['rate'] * 100:g}%", p["value"] * p["rate"])
        if p["ask"] == "cgst":
            if p["inter"]:
                return step("Inter-state supply: only IGST is charged, so CGST is nil", 0.0)
            return step("Intra-state supply: GST splits equally, so CGST = GST / 2", tax / 2)
        if p["ask"] == "igst_or_total":
            return tax
        return step("Invoice total = taxable value + GST", p["value"] + tax)

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        dest = p["s2"] if p["inter"] and p["s2"] != p["s1"] else ("another state" if p["inter"] else p["s1"])
        supply = "an inter-state" if p["inter"] else "an intra-state"
        ctx = (
            f"{p['seller']}, registered in {p['s1']}, makes {supply} supply of goods to a buyer in {dest}. "
            f"Taxable value: {inr(p['value'])}. Applicable GST rate: {p['rate'] * 100:.0f}%."
        )
        q = {
            "cgst": "What is the CGST amount charged on the invoice?",
            "igst_or_total": "What is the total GST charged on the invoice (CGST+SGST, or IGST)?",
            "invoice_total": "What is the total invoice value including GST?",
        }[p["ask"]]
        return q, ctx


@template("gst_itc_net", "gst_computation", "med", "INR", "cgst_act")
class GstItcNet:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        out_intra = money(rng, 100_000, 3_000_000, 1_000)
        out_inter = money(rng, 0, 2_000_000, 1_000)
        rate = rng.choice([0.05, 0.18])
        o_c = out_intra * rate / 2
        o_i = out_inter * rate
        return {
            "out_intra": out_intra,
            "out_inter": out_inter,
            "rate": rate,
            "itc_c": round(o_c * rng.uniform(0.2, 0.95)),
            "itc_i": round(o_i * rng.uniform(0.0, 0.95)),
            "firm": rng.choice(COMPANIES),
            "month": rng.choice(["April", "July", "October", "January"]),
        }

    @staticmethod
    def solve(p: Params) -> float:
        out_tax = step(
            f"Output GST = (intra-state + inter-state sales) x {p['rate'] * 100:g}%",
            p["out_intra"] * p["rate"] + p["out_inter"] * p["rate"],
        )
        itc = step("Input tax credit = CGST + SGST (equal amounts) + IGST", 2 * p["itc_c"] + p["itc_i"])
        return step("Net GST payable in cash = output GST - input tax credit", out_tax - itc)

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        rows = [
            ("Intra-state taxable outward supplies", p["out_intra"]),
            ("Inter-state taxable outward supplies", p["out_inter"]),
            ("Eligible ITC - CGST", p["itc_c"]),
            ("Eligible ITC - SGST", p["itc_c"]),
            ("Eligible ITC - IGST", p["itc_i"]),
        ]
        ctx = f"{p['firm']} - GST data for {p['month']} (all outward supplies taxed at {p['rate'] * 100:.0f}%).\n" + render_table(
            rows, rng, ("Item", "Amount")
        )
        q = "Each ITC head is fully utilisable against its own liability. What is the total GST payable in cash for the month?"
        return q, ctx


@template("gst_rcm_legal", "gst_computation", "hard", "INR", "cgst_act")
class GstRcmLegal:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        n = rng.randint(2, 4)
        return {
            "fees": [money(rng, 20_000, 400_000, 500) for _ in range(n)],
            "discount_pct": rng.choice([0, 5, 10]),
            "ask": rng.choice(["sgst", "total"]),
            "firm": rng.choice(COMPANIES),
            "advocate": rng.choice(PEOPLE),
        }

    @staticmethod
    def solve(p: Params) -> float:
        disc = f" less the {p['discount_pct']}% discount" if p["discount_pct"] else ""
        value = step(f"Taxable value = total fees{disc}", sum(p["fees"]) * (1 - p["discount_pct"] / 100))
        tax = step(
            f"GST paid by the business under reverse charge = value x {R.GST_RCM_LEGAL_SERVICES_RATE * 100:g}%",
            value * R.GST_RCM_LEGAL_SERVICES_RATE,
        )
        return step("Same-state supply: SGST = GST / 2", tax / 2) if p["ask"] == "sgst" else tax

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        bills = "; ".join(f"Bill {i + 1}: {inr(f)}" for i, f in enumerate(p["fees"]))
        disc = f" The advocate allows a {p['discount_pct']}% discount on the total fees, shown on the bill." if p["discount_pct"] else ""
        ctx = (
            f"{p['firm']} (a registered business entity) received legal services from advocate {p['advocate']} "
            f"in the same state. Fees billed: {bills}.{disc} Legal services by an advocate to a business entity are "
            f"taxed under reverse charge at {R.GST_RCM_LEGAL_SERVICES_RATE * 100:.0f}%."
        )
        q = (
            "How much SGST must the recipient pay under reverse charge?"
            if p["ask"] == "sgst"
            else "What is the total GST the recipient must pay under reverse charge?"
        )
        return q, ctx


# ==================================== TDS ====================================
@template("tds_194j", "tds", "easy", "INR", "tds_thresholds")
class Tds194J:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        n = rng.randint(1, 4)
        return {
            "payments": [money(rng, 5_000, 40_000, 500) for _ in range(n)],
            "payer": rng.choice(COMPANIES),
            "payee": rng.choice(PEOPLE),
        }

    @staticmethod
    def solve(p: Params) -> float:
        total = step("Total professional fees for the year", sum(p["payments"]))
        if total > R.TDS_194J_THRESHOLD:
            return step(
                f"Total is above {inr(R.TDS_194J_THRESHOLD)}, so TDS = total x {R.TDS_194J_PROFESSIONAL_RATE * 100:g}%",
                total * R.TDS_194J_PROFESSIONAL_RATE,
            )
        return step(f"Total is not above {inr(R.TDS_194J_THRESHOLD)}, so no TDS", 0.0)

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        pays = ", ".join(inr(x) for x in p["payments"])
        ctx = (
            f"During FY 2025-26, {p['payer']} paid professional fees to {p['payee']} (a chartered accountant) "
            f"in these amounts: {pays}. Section 194J: TDS at {R.TDS_194J_PROFESSIONAL_RATE * 100:.0f}% on professional fees "
            f"if the aggregate for the year exceeds {inr(R.TDS_194J_THRESHOLD)}."
        )
        return "What is the total TDS deductible under section 194J for the year?", ctx


@template("tds_194c", "tds", "med", "INR", "tds_thresholds")
class Tds194C:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        n = rng.randint(2, 5)
        return {
            "payments": [money(rng, 5_000, 45_000, 500) for _ in range(n)],
            "ind": rng.random() < 0.5,
            "payer": rng.choice(COMPANIES),
            "payee": rng.choice(PEOPLE + COMPANIES),
        }

    @staticmethod
    def solve(p: Params) -> float:
        rate = R.TDS_194C_RATE_IND_HUF if p["ind"] else R.TDS_194C_RATE_OTHERS
        total = step("Total contract payments in the year", sum(p["payments"]))
        if total > R.TDS_194C_AGGREGATE:
            return step(
                f"Total is above the yearly limit {inr(R.TDS_194C_AGGREGATE)}, so TDS on every payment at {rate * 100:g}%", total * rate
            )
        return step(
            f"Total is within the yearly limit: TDS only on single payments above {inr(R.TDS_194C_SINGLE)}, at {rate * 100:g}%",
            sum(x * rate for x in p["payments"] if x > R.TDS_194C_SINGLE),
        )

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        who = "an individual contractor" if p["ind"] else "a contractor that is a partnership firm"
        pays = ", ".join(inr(x) for x in p["payments"])
        ctx = (
            f"{p['payer']} made these contract payments to {p['payee']}, {who}, during FY 2025-26: {pays}. "
            f"Section 194C: TDS applies to a single payment above {inr(R.TDS_194C_SINGLE)}, or to all payments once the "
            f"yearly aggregate exceeds {inr(R.TDS_194C_AGGREGATE)}. Rate: {R.TDS_194C_RATE_IND_HUF * 100:.0f}% for individuals/HUF, "
            f"{R.TDS_194C_RATE_OTHERS * 100:.0f}% for others."
        )
        return "What is the total TDS deductible under section 194C for these payments?", ctx


@template("tds_194i", "tds", "med", "INR", "tds_thresholds")
class Tds194I:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        return {
            "rent": money(rng, 20_000, 200_000, 1_000),
            "months": rng.randint(3, 12),
            "plant": rng.random() < 0.35,
            "payer": rng.choice(COMPANIES),
            "payee": rng.choice(PEOPLE),
        }

    @staticmethod
    def solve(p: Params) -> float:
        if p["rent"] <= R.TDS_194I_MONTHLY_THRESHOLD:
            return step(f"Monthly rent is not above {inr(R.TDS_194I_MONTHLY_THRESHOLD)}, so no TDS", 0.0)
        rate = R.TDS_194I_PLANT_RATE if p["plant"] else R.TDS_194I_LAND_BUILDING_RATE
        return step(f"TDS = monthly rent x {p['months']} months x {rate * 100:g}%", p["rent"] * p["months"] * rate)

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        asset = "plant and machinery" if p["plant"] else "an office building"
        ctx = (
            f"{p['payer']} pays {p['payee']} monthly rent of {inr(p['rent'])} for {asset}, for {p['months']} months of FY 2025-26. "
            f"Section 194I: TDS applies when rent exceeds {inr(R.TDS_194I_MONTHLY_THRESHOLD)} per month; rate "
            f"{R.TDS_194I_PLANT_RATE * 100:.0f}% for plant/machinery, {R.TDS_194I_LAND_BUILDING_RATE * 100:.0f}% for land/building."
        )
        return "What is the total TDS deducted on rent for the period?", ctx


@template("tds_mixed", "tds", "hard", "INR", "tds_thresholds")
class TdsMixed:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        return {
            "commission": money(rng, 5_000, 60_000, 500),
            "interest": money(rng, 2_000, 30_000, 100),
            "prof": money(rng, 20_000, 90_000, 500),
            "payer": rng.choice(COMPANIES),
            "payee": rng.choice(PEOPLE),
        }

    @staticmethod
    def solve(p: Params) -> float:
        t = 0.0
        if p["commission"] > R.TDS_194H_THRESHOLD:
            t += step(
                f"Commission is above {inr(R.TDS_194H_THRESHOLD)}: TDS at {R.TDS_194H_RATE * 100:g}%", p["commission"] * R.TDS_194H_RATE
            )
        else:
            step(f"Commission is not above {inr(R.TDS_194H_THRESHOLD)}: no TDS", 0.0)
        if p["interest"] > R.TDS_194A_OTHER_THRESHOLD:
            t += step(
                f"Interest is above {inr(R.TDS_194A_OTHER_THRESHOLD)}: TDS at {R.TDS_194A_RATE * 100:g}%", p["interest"] * R.TDS_194A_RATE
            )
        else:
            step(f"Interest is not above {inr(R.TDS_194A_OTHER_THRESHOLD)}: no TDS", 0.0)
        if p["prof"] > R.TDS_194J_THRESHOLD:
            t += step(
                f"Professional fees are above {inr(R.TDS_194J_THRESHOLD)}: TDS at {R.TDS_194J_PROFESSIONAL_RATE * 100:g}%",
                p["prof"] * R.TDS_194J_PROFESSIONAL_RATE,
            )
        else:
            step(f"Professional fees are not above {inr(R.TDS_194J_THRESHOLD)}: no TDS", 0.0)
        return step("Total TDS = sum of the three", t)

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        rows = [
            ("Commission (sec 194H)", p["commission"]),
            ("Interest on loan, payer is not a bank (sec 194A)", p["interest"]),
            ("Professional fees (sec 194J)", p["prof"]),
        ]
        rules = (
            f"Rules (FY 2025-26, annual thresholds): 194H {R.TDS_194H_RATE * 100:.0f}% above {inr(R.TDS_194H_THRESHOLD)}; "
            f"194A {R.TDS_194A_RATE * 100:.0f}% above {inr(R.TDS_194A_OTHER_THRESHOLD)}; "
            f"194J {R.TDS_194J_PROFESSIONAL_RATE * 100:.0f}% above {inr(R.TDS_194J_THRESHOLD)}."
        )
        ctx = (
            f"Annual payments by {p['payer']} to {p['payee']} (resident individual):\n"
            + render_table(rows, rng, ("Payment", "Amount"))
            + "\n"
            + rules
        )
        return "What is the total TDS the payer must deduct across all three payments?", ctx


# ================================= Income tax =================================
@template("it_new_regime", "income_tax", "med", "INR", "income_tax_slabs", tolerance=0.002)
class ItNewRegime:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        return {"salary": money(rng, 600_000, 4_500_000, 5_000), "person": rng.choice(PEOPLE)}

    @staticmethod
    def solve(p: Params) -> float:
        taxable = step(
            f"Taxable income = salary - standard deduction {inr(R.NEW_REGIME_STD_DEDUCTION)}",
            max(0, p["salary"] - R.NEW_REGIME_STD_DEDUCTION),
        )
        step("Tax on the new-regime slabs, before rebate and cess", R.slab_tax(taxable, R.NEW_REGIME_SLABS))
        return step("Tax after the section 87A rebate (with marginal relief), plus 4% cess", R.income_tax(taxable, "new"))

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        ctx = (
            f"{p['person']} (resident, age 34) has gross salary of {inr(p['salary'])} for FY 2025-26 and no other income. "
            "They opt for the new tax regime (section 115BAC). " + new_regime_rules()
        )
        return "What is the total income tax payable including 4% health and education cess (ignore rounding)?", ctx


@template("it_old_regime", "income_tax", "med", "INR", "income_tax_slabs", tolerance=0.002)
class ItOldRegime:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        return {
            "salary": money(rng, 500_000, 4_000_000, 5_000),
            "c80": money(rng, 20_000, 220_000, 1_000),
            "d80": money(rng, 0, 40_000, 500),
            "person": rng.choice(PEOPLE),
        }

    @staticmethod
    def solve(p: Params) -> float:
        ded = step(
            f"Deductions = 80C (capped at {inr(R.SEC_80C_CAP)}) + 80D (capped at {inr(R.SEC_80D_SELF_CAP)})",
            min(p["c80"], R.SEC_80C_CAP) + min(p["d80"], R.SEC_80D_SELF_CAP),
        )
        taxable = step(
            f"Taxable income = salary - standard deduction {inr(R.OLD_REGIME_STD_DEDUCTION)} - deductions",
            max(0, p["salary"] - R.OLD_REGIME_STD_DEDUCTION - ded),
        )
        step("Tax on the old-regime slabs, before rebate and cess", R.slab_tax(taxable, R.OLD_REGIME_SLABS))
        return step("Tax after the section 87A rebate, plus 4% cess", R.income_tax(taxable, "old"))

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        ctx = (
            f"{p['person']} (resident, age 41) earns gross salary of {inr(p['salary'])} in FY 2025-26 and opts for the old regime. "
            f"Investments eligible under 80C: {inr(p['c80'])}. Health insurance premium for self (80D): {inr(p['d80'])}. "
            "Assume standard deduction applies and caps are 80C Rs 1,50,000 and 80D Rs 25,000. " + old_regime_rules()
        )
        return "What is the total income tax payable including 4% cess (ignore rounding)?", ctx


@template("it_regime_compare", "income_tax", "hard", "INR", "income_tax_slabs", tolerance=0.002)
class ItRegimeCompare:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        return {
            "salary": money(rng, 800_000, 3_500_000, 5_000),
            "c80": money(rng, 50_000, 150_000, 1_000),
            "d80": money(rng, 10_000, 25_000, 500),
            "person": rng.choice(PEOPLE),
        }

    @staticmethod
    def solve(p: Params) -> float:
        new = ItNewRegime.solve(p)
        old = ItOldRegime.solve(p)
        return step("Difference = |new-regime tax - old-regime tax|", abs(new - old))

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        ctx = (
            f"{p['person']} has gross salary {inr(p['salary'])} for FY 2025-26, 80C investments {inr(p['c80'])} and "
            f"80D premium {inr(p['d80'])}. Compare the new regime (standard deduction Rs 75,000, no 80C/80D) and the "
            "old regime (standard deduction Rs 50,000, 80C and 80D allowed). Include 4% cess in both. "
            + new_regime_rules()
            + " "
            + old_regime_rules()
        )
        return "By how many rupees does the cheaper regime reduce total tax compared to the other?", ctx


# ============================ Interest / EMI / annuity ============================
@template("emi", "interest_emi", "easy", "INR", "formula", tolerance=0.005)
class Emi:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        return {
            "principal": money(rng, 200_000, 8_000_000, 10_000),
            "rate": rng.choice([7.5, 8.25, 8.75, 9.5, 10.5, 12.0, 13.5]),
            "years": rng.choice([3, 5, 10, 15, 20]),
            "person": rng.choice(PEOPLE),
        }

    @staticmethod
    def solve(p: Params) -> float:
        r, n = p["rate"] / 1200, p["years"] * 12
        return step(
            f"EMI = P x r x (1+r)^n / ((1+r)^n - 1), with monthly rate r = {p['rate']}% / 12 and n = {n} months",
            p["principal"] * r * (1 + r) ** n / ((1 + r) ** n - 1),
        )

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        ctx = (
            f"{p['person']} takes a loan of {inr(p['principal'])} at {p['rate']}% per annum, reducing balance, "
            f"repaid in equal monthly instalments over {p['years']} years."
        )
        return "What is the monthly EMI?", ctx


@template("emi_interest_total", "interest_emi", "med", "INR", "formula", tolerance=0.005)
class EmiInterestTotal:
    sample = Emi.sample

    @staticmethod
    def solve(p: Params) -> float:
        paid = step(f"Total paid = EMI x {p['years'] * 12} months", Emi.solve(p) * p["years"] * 12)
        return step("Total interest = total paid - loan amount", paid - p["principal"])

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        _, ctx = Emi.render(p, rng)
        return "What is the total interest paid over the life of the loan?", ctx


@template("compound_interest", "interest_emi", "easy", "INR", "formula", tolerance=0.005)
class CompoundInterest:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        return {
            "p": money(rng, 50_000, 5_000_000, 1_000),
            "rate": rng.choice([6.5, 7.0, 7.25, 7.75, 8.0]),
            "years": rng.randint(1, 10),
            "m": rng.choice([1, 2, 4, 12]),
        }

    @staticmethod
    def solve(p: Params) -> float:
        return step(
            f"Maturity value = P x (1 + {p['rate']}% / {p['m']})^({p['m']} x {p['years']})",
            p["p"] * (1 + p["rate"] / 100 / p["m"]) ** (p["m"] * p["years"]),
        )

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        freq = {1: "annually", 2: "half-yearly", 4: "quarterly", 12: "monthly"}[p["m"]]
        ctx = f"A fixed deposit of {inr(p['p'])} earns {p['rate']}% per annum compounded {freq} for {p['years']} years."
        return "What is the maturity value?", ctx


@template("annuity_fv", "interest_emi", "hard", "INR", "formula", tolerance=0.005)
class AnnuityFv:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        return {
            "sip": money(rng, 1_000, 100_000, 500),
            "rate": rng.choice([8.0, 10.0, 12.0, 14.0]),
            "years": rng.choice([5, 10, 15, 20]),
            "due": rng.random() < 0.5,
        }

    @staticmethod
    def solve(p: Params) -> float:
        r, n = p["rate"] / 1200, p["years"] * 12
        fv = step(f"Future value of {n} monthly payments made at month end = SIP x ((1+r)^n - 1) / r", p["sip"] * ((1 + r) ** n - 1) / r)
        return step("Payments at the start of each month earn one extra month: x (1+r)", fv * (1 + r)) if p["due"] else fv

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        when = "at the start" if p["due"] else "at the end"
        ctx = (
            f"An investor puts {inr(p['sip'])} into a SIP {when} of every month for {p['years']} years. "
            f"Assume a constant return of {p['rate']}% per annum compounded monthly."
        )
        return "What is the corpus at the end of the period?", ctx


# ================================ Depreciation ================================
@template("dep_slm", "depreciation", "easy", "INR", "formula")
class DepSlm:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        cost = money(rng, 100_000, 5_000_000, 1_000)
        return {
            "cost": cost,
            "salvage": round(cost * rng.choice([0, 0.05, 0.1])),
            "life": rng.choice([5, 8, 10, 15]),
            "asset": rng.choice(["machine", "delivery van", "server rack", "generator"]),
        }

    @staticmethod
    def solve(p: Params) -> float:
        return step(f"Yearly depreciation = (cost - residual value) / {p['life']} years", (p["cost"] - p["salvage"]) / p["life"])

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        ctx = f"A {p['asset']} costs {inr(p['cost'])}, has a useful life of {p['life']} years and a residual value of {inr(p['salvage'])}."
        return "What is the annual depreciation under the straight-line method?", ctx


@template("dep_wdv", "depreciation", "med", "INR", "formula")
class DepWdv:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        return {
            "cost": money(rng, 100_000, 5_000_000, 1_000),
            "rate": rng.choice([10, 15, 20, 25, 40]),
            "years": rng.randint(2, 6),
            "ask": rng.choice(["book", "dep_last"]),
        }

    @staticmethod
    def solve(p: Params) -> float:
        wdv = step(
            f"Book value at the start of year {p['years']} = cost x (1 - {p['rate']}%)^{p['years'] - 1}",
            p["cost"] * (1 - p["rate"] / 100) ** (p["years"] - 1),
        )
        if p["ask"] == "book":
            return step(f"Book value at the end of year {p['years']} = opening value x (1 - {p['rate']}%)", wdv * (1 - p["rate"] / 100))
        return step(f"Depreciation for year {p['years']} = opening value x {p['rate']}%", wdv * p["rate"] / 100)

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        ctx = (
            f"Equipment bought for {inr(p['cost'])} is depreciated at {p['rate']}% per year on the written-down value, starting in year 1."
        )
        q = (
            f"What is the book value at the end of year {p['years']}?"
            if p["ask"] == "book"
            else f"What is the depreciation charge for year {p['years']}?"
        )
        return q, ctx


@template("dep_it_block", "depreciation", "hard", "INR", "it_depreciation_rules")
class DepItBlock:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        return {
            "opening": money(rng, 200_000, 4_000_000, 1_000),
            "add1": money(rng, 50_000, 1_500_000, 1_000),
            "add2": money(rng, 50_000, 1_500_000, 1_000),
            "sale": money(rng, 0, 400_000, 1_000),
            "rate": rng.choice([15, 40]),
        }

    @staticmethod
    def solve(p: Params) -> float:
        full = step("Opening block + addition used 180 days or more - sale proceeds", p["opening"] + p["add1"] - p["sale"])
        r = p["rate"] / 100
        if full < 0:
            return step(
                f"That amount is negative, so only the short-use addition gets half the rate: {p['rate'] / 2:g}%", p["add2"] * r / 2
            )
        a = step(f"Full-rate depreciation on that amount at {p['rate']}%", full * r)
        b = step(f"Addition used under 180 days gets half the rate: {p['rate'] / 2:g}%", p["add2"] * r / 2)
        return step("Total depreciation on the block", a + b)

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        rows = [
            ("Opening WDV of block (1 Apr 2025)", p["opening"]),
            ("Addition on 10 Jun 2025 (used from same day)", p["add1"]),
            ("Addition on 5 Jan 2026 (put to use same day)", p["add2"]),
            ("Sale proceeds of an asset of the block (Aug 2025)", p["sale"]),
        ]
        ctx = (
            f"Income-tax block of plant and machinery, rate {p['rate']}% (WDV). An asset put to use for less than "
            f"{R.IT_HALF_RATE_DAYS} days in the year gets half the normal rate. No additional depreciation.\n"
            + render_table(rows, rng, ("Particulars", "Amount"))
        )
        return "What is the depreciation allowable on the block for FY 2025-26?", ctx


# ================================ Ratio analysis ================================
def _statement(rng: random.Random) -> Params:
    ca = money(rng, 500_000, 20_000_000, 10_000)
    return {
        "company": rng.choice(COMPANIES),
        "current_assets": ca,
        "inventory": round(ca * rng.uniform(0.15, 0.5), -3),
        "current_liabilities": money(rng, 300_000, 15_000_000, 10_000),
        "equity": money(rng, 2_000_000, 50_000_000, 10_000),
        "debt": money(rng, 0, 30_000_000, 10_000),
        "revenue": money(rng, 5_000_000, 100_000_000, 10_000),
        "ebit": 0,
        "interest": 0,
        "net_profit": 0,
    }


def _finish_statement(p: Params, rng: random.Random) -> Params:
    p["ebit"] = round(p["revenue"] * rng.uniform(0.05, 0.25), -3)
    p["interest"] = max(1_000, round(p["debt"] * rng.uniform(0.07, 0.12), -3))
    p["net_profit"] = round((p["ebit"] - p["interest"]) * 0.75, -3)
    return p


_RATIOS: dict[str, tuple[str, Callable[[Params], float], str]] = {
    "current": ("current ratio", lambda p: p["current_assets"] / p["current_liabilities"], "easy"),
    "quick": (
        "quick ratio (current assets less inventory, over current liabilities)",
        lambda p: (p["current_assets"] - p["inventory"]) / p["current_liabilities"],
        "med",
    ),
    "de": ("debt-to-equity ratio", lambda p: p["debt"] / p["equity"], "easy"),
    "icr": ("interest coverage ratio (EBIT / interest)", lambda p: p["ebit"] / p["interest"], "med"),
    "npm": ("net profit margin in percent", lambda p: 100 * p["net_profit"] / p["revenue"], "med"),
    "roe": ("return on equity in percent (net profit / equity)", lambda p: 100 * p["net_profit"] / p["equity"], "med"),
}


def _ratio_template(key: str) -> None:
    label, fn, diff = _RATIOS[key]

    class _T:
        @staticmethod
        def sample(rng: random.Random) -> Params:
            p = _finish_statement(_statement(rng), rng)
            if key == "de" and p["debt"] == 0:
                p["debt"] = 1_000_000
            return p

        @staticmethod
        def solve(p: Params) -> float:
            return step(f"{label[0].upper()}{label[1:]}, from the statement figures", fn(p))

        @staticmethod
        def render(p: Params, rng: random.Random) -> tuple[str, str]:
            rows = [
                ("Current assets", p["current_assets"]),
                ("Inventory (included in current assets)", p["inventory"]),
                ("Current liabilities", p["current_liabilities"]),
                ("Shareholders' equity", p["equity"]),
                ("Long-term borrowings", p["debt"]),
                ("Revenue from operations", p["revenue"]),
                ("EBIT", p["ebit"]),
                ("Finance costs", p["interest"]),
                ("Profit after tax", p["net_profit"]),
            ]
            ctx = f"Extract from the FY 2024-25 financial statements of {p['company']}:\n" + render_table(
                rows, rng, ("Line item", "Amount")
            )
            return f"Compute the {label}.", ctx

    unit = "%" if key in ("npm", "roe") else "ratio"
    template(f"ratio_{key}", "ratio_analysis", diff, unit, "formula", tolerance=0.01)(_T)


for _k in _RATIOS:
    _ratio_template(_k)


# ============================ Ind-AS style adjustments ============================
@template("indas116_lease", "ind_as", "hard", "INR", "ind_as")
class IndAs116:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        return {
            "payment": money(rng, 100_000, 3_000_000, 1_000),
            "years": rng.randint(3, 8),
            "rate": rng.choice([8, 9, 10, 11, 12]),
            "lessee": rng.choice(COMPANIES),
        }

    @staticmethod
    def solve(p: Params) -> float:
        r = p["rate"] / 100
        return step(
            f"Lease liability = present value of {p['years']} yearly payments at {p['rate']}%: payment x (1 - (1+r)^-n) / r",
            p["payment"] * (1 - (1 + r) ** -p["years"]) / r,
        )

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        ctx = (
            f"{p['lessee']} leases a warehouse for {p['years']} years with annual lease payments of {inr(p['payment'])} payable at the "
            f"end of each year. The incremental borrowing rate is {p['rate']}%. No initial direct costs or incentives."
        )
        return "Under Ind AS 116, what is the lease liability at commencement?", ctx


@template("indas116_interest", "ind_as", "hard", "INR", "ind_as")
class IndAs116Interest:
    sample = IndAs116.sample

    @staticmethod
    def solve(p: Params) -> float:
        liab = IndAs116.solve(p)
        r = p["rate"] / 100
        liab_after_1 = step(f"Liability after year 1 = liability x (1 + {p['rate']}%) - payment", liab * (1 + r) - p["payment"])
        return step(f"Interest for year 2 = liability after year 1 x {p['rate']}%", liab_after_1 * r)

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        _, ctx = IndAs116.render(p, rng)
        return "Under Ind AS 116, what is the interest expense on the lease liability in year 2?", ctx


@template("indas115_alloc", "ind_as", "med", "INR", "ind_as")
class IndAs115:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        a, b, c = (money(rng, 10_000, 500_000, 1_000) for _ in range(3))
        disc = rng.uniform(0.05, 0.2)
        return {
            "ssp": [a, b, c],
            "price": round((a + b + c) * (1 - disc), -2),
            "ask": rng.randrange(3),
            "seller": rng.choice(COMPANIES),
        }

    @staticmethod
    def solve(p: Params) -> float:
        total = step("Sum of stand-alone selling prices", sum(p["ssp"]))
        return step("Share of the contract price = price x this item's stand-alone price / sum", p["price"] * p["ssp"][p["ask"]] / total)

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        names = ["hardware", "installation service", "2-year support"]
        rows = [(f"Standalone selling price - {n}", v) for n, v in zip(names, p["ssp"], strict=True)]
        ctx = f"{p['seller']} sells a bundle for {inr(p['price'])}. No discount relates to a specific item.\n" + render_table(
            rows, rng, ("Item", "Amount")
        )
        return f"Under Ind AS 115, how much of the transaction price is allocated to the {names[p['ask']]}?", ctx


@template("indas2_nrv", "ind_as", "med", "INR", "ind_as")
class IndAs2:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        items = []
        for _ in range(rng.randint(2, 4)):
            cost = money(rng, 50_000, 800_000, 1_000)
            items.append((cost, round(cost * rng.uniform(0.7, 1.3), -3), round(cost * rng.uniform(0.0, 0.08), -2)))
        return {"items": items, "firm": rng.choice(COMPANIES)}

    @staticmethod
    def solve(p: Params) -> float:
        values = [
            step(f"Item {i + 1}: lower of cost {inr(c)} and net realisable value {inr(sp - sc)}", min(c, sp - sc))
            for i, (c, sp, sc) in enumerate(p["items"])
        ]
        return step("Inventory value = sum over items", sum(values))

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        lines = [
            f"Item {chr(65 + i)}: cost {inr(c)}, estimated selling price {inr(sp)}, estimated costs to sell {inr(sc)}"
            for i, (c, sp, sc) in enumerate(p["items"])
        ]
        ctx = f"Closing inventory of {p['firm']}, measured item by item:\n" + "\n".join(lines)
        return "Under Ind AS 2, at what total amount should inventory be carried?", ctx


@template("indas109_eir", "ind_as", "hard", "INR", "ind_as")
class IndAs109:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        face = money(rng, 1_000_000, 20_000_000, 100_000)
        return {
            "face": face,
            "coupon": rng.choice([6, 7, 8]),
            "eir": rng.choice([8, 9, 10, 11]),
            "cost": round(face * rng.uniform(0.9, 0.98), -3),
            "holder": rng.choice(COMPANIES),
        }

    @staticmethod
    def solve(p: Params) -> float:
        step(f"Interest income at the effective rate = cost x {p['eir']}%", p["cost"] * p["eir"] / 100)
        step(f"Cash coupon received = face value x {p['coupon']}%", p["face"] * p["coupon"] / 100)
        return step("Carrying amount = cost + interest income - coupon", p["cost"] * (1 + p["eir"] / 100) - p["face"] * p["coupon"] / 100)

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        ctx = (
            f"{p['holder']} buys a bond with face value {inr(p['face'])} for {inr(p['cost'])}, held at amortised cost. "
            f"Coupon {p['coupon']}% paid annually at year end; effective interest rate {p['eir']}%."
        )
        return "Under Ind AS 109, what is the carrying amount at the end of year 1?", ctx


# ============================= GSTR reconciliation =============================
@template("gstr_2b_recon", "gstr_reconciliation", "med", "INR", "cgst_act")
class Gstr2bRecon:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        n = rng.randint(4, 7)
        inv = []
        for i in range(n):
            tax = money(rng, 2_000, 200_000, 10)
            status = rng.choices(["match", "missing", "short"], [0.6, 0.25, 0.15])[0]
            in_2b = 0 if status == "missing" else (tax if status == "match" else round(tax * rng.uniform(0.5, 0.95), -1))
            inv.append(
                {
                    "no": f"INV-{rng.randint(100, 999)}{i}",
                    "supplier": rng.choice(COMPANIES),
                    "books": tax,
                    "gstr2b": in_2b,
                }
            )
        return {"invoices": inv, "ask": rng.choice(["eligible", "gap"]), "firm": rng.choice(COMPANIES)}

    @staticmethod
    def solve(p: Params) -> float:
        eligible = step(
            "Eligible input tax credit = for each invoice, the lower of the books and GSTR-2B amounts",
            sum(min(x["books"], x["gstr2b"]) for x in p["invoices"]),
        )
        if p["ask"] == "eligible":
            return eligible
        books = step("Input tax credit claimed in the books", sum(x["books"] for x in p["invoices"]))
        return step("Credit at risk = claimed in books - eligible", books - eligible)

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        rows = ["| Invoice | Supplier | GST as per purchase register | GST as per GSTR-2B |", "|---|---|---|---|"]
        rows += [
            f"| {x['no']} | {x['supplier']} | {inr(x['books'])} | {inr(x['gstr2b']) if x['gstr2b'] else 'not reflected'} |"
            for x in p["invoices"]
        ]
        ctx = (
            f"{p['firm']} reconciles inward supplies for the month. "
            f"ITC is allowed only to the extent reflected in GSTR-2B, and never above the books.\n" + "\n".join(rows)
        )
        q = (
            "What is the total ITC the firm can claim this month?"
            if p["ask"] == "eligible"
            else "What is the total ITC in the purchase register that cannot be claimed this month?"
        )
        return q, ctx


@template("gstr_1_3b_diff", "gstr_reconciliation", "easy", "INR", "cgst_act")
class Gstr13bDiff:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        months = rng.sample(["April", "May", "June", "July", "August", "September"], 3)
        g1 = [money(rng, 50_000, 900_000, 10) for _ in months]
        g3 = [x - rng.choice([0, 0, money(rng, 100, 40_000, 10)]) for x in g1]
        return {"months": months, "gstr1": g1, "gstr3b": g3, "firm": rng.choice(COMPANIES)}

    @staticmethod
    def solve(p: Params) -> float:
        a = step("Tax declared on sales in GSTR-1", sum(p["gstr1"]))
        b = step("Tax paid in GSTR-3B", sum(p["gstr3b"]))
        return step("Shortfall = GSTR-1 - GSTR-3B", a - b)

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        rows = ["Month,Output tax in GSTR-1,Output tax paid in GSTR-3B"]
        rows += [f"{m},{inr(a)},{inr(b)}" for m, a, b in zip(p["months"], p["gstr1"], p["gstr3b"], strict=True)]
        ctx = f"{p['firm']} compares outward tax reported in GSTR-1 with tax paid via GSTR-3B for the quarter:\n" + "\n".join(rows)
        return "What is the total short payment of output tax for the quarter (GSTR-1 minus GSTR-3B)?", ctx


@template("gstr_interest", "gstr_reconciliation", "hard", "INR", "cgst_act")
class GstrInterest:
    @staticmethod
    def sample(rng: random.Random) -> Params:
        return {"short": money(rng, 10_000, 500_000, 10), "days": rng.randint(15, 200), "firm": rng.choice(COMPANIES)}

    @staticmethod
    def solve(p: Params) -> float:
        return step(f"Interest = shortfall x 18% a year x {p['days']} days / 365", p["short"] * 0.18 * p["days"] / 365)

    @staticmethod
    def render(p: Params, rng: random.Random) -> tuple[str, str]:
        ctx = (
            f"Reconciliation shows {p['firm']} short-paid output tax of {inr(p['short'])} in GSTR-3B. The shortfall is paid "
            f"{p['days']} days after the due date. "
            f"Interest under section 50(1) of the CGST Act is 18% per annum, simple, on a day basis (365-day year)."
        )
        return "What interest is payable on the delayed tax?", ctx


CATEGORIES = sorted({t.category for t in TEMPLATES.values()})

"""Home loan rules of the EU countries and Ukraine.

`countries/<CODE>.json` holds the rules of one country, each with its source. A rule may have a
`next` part: values that replace the current ones from a date.
"""

import json
from datetime import date
from decimal import Decimal
from functools import cache
from importlib.resources import files

from .loan import ZERO, Loan, annuity_payment, monthly_interest, to_cents

_FOLDER = files(__package__).joinpath("countries")
CODES = tuple(sorted(file.name[:-5] for file in _FOLDER.iterdir() if file.name.endswith(".json")))
_TEXT = ("status", "summary", "source", "source_name", "official")


@cache
def load(code: str) -> dict:
    text = _FOLDER.joinpath(f"{code}.json").read_text("utf-8")
    return json.loads(text, parse_float=Decimal, parse_int=Decimal)


def _in_force(rule: dict, today: date) -> dict:
    later = rule.get("next")
    if later and date.fromisoformat(later["from"]) <= today:
        return rule | later
    return rule


def income_kind(code: str) -> str | None:
    """Whether the country's limits count "net" or "gross" income, or None without such limits."""
    rules = load(code)
    if "percent" in rules["max_payment_share"]:
        return rules["max_payment_share"]["of"]
    if "times" in rules["max_debt_to_income"]:
        return rules["max_debt_to_income"]["of"]
    return None


def _limit(rule: dict, name: str, first_home: bool) -> Decimal | None:
    if first_home and f"first_buyer_{name}" in rule:
        return rule[f"first_buyer_{name}"]
    return rule.get(name)


def purchase_tax(rule: dict, price: Decimal, first_home: bool) -> Decimal:
    """Tax on buying a home for `price`."""
    brackets = rule["brackets"]
    if first_home:
        brackets = rule.get("first_buyer_brackets", brackets)
    tax = start = ZERO
    for bracket in brackets:
        end = bracket["up_to"]
        part = price if end is None else min(price, end)
        if bracket.get("whole_price"):
            tax = price * bracket["percent"] / 100
        else:
            tax += (part - start) * bracket["percent"] / 100
        if end is None or price <= end:
            break
        start = end
    tax = tax - rule.get("credit", 0)
    return to_cents(max(tax, rule.get("minimum", ZERO)) + rule.get("amount", 0))


def _highest_payment(loan: Loan) -> Decimal:
    # Without the last payment, which also holds the rounding of all others.
    rows = loan.schedule[:-1] or loan.schedule
    return max(row.payment - row.extra for row in rows)


def _tested_payment(loan: Loan, test: dict) -> Decimal:
    """The highest regular payment, or the test payment of the lender's rules if it is higher.

    The test may `add` points up to `max_rate`, use at least `min_rate`, or spread the loan over
    exactly `years` or at most `max_years`. It starts from the first rate: later rates count in the
    highest regular payment.
    """
    highest = _highest_payment(loan)
    if not test or loan.months <= test.get("over_years", 0) * 12:
        return highest
    rate = loan.annual_rate
    raised = rate + test.get("add", 0)
    rate = max(rate, test.get("min_rate", rate), min(raised, test.get("max_rate", raised)))
    months = int(test.get("years", 0)) * 12 or loan.months
    if "max_years" in test:
        months = min(months, int(test["max_years"]) * 12)
    if loan.type == "diff":
        tested = to_cents(loan.principal / months) + monthly_interest(loan.principal, rate)
    else:
        tested = annuity_payment(loan.principal, rate, months)
    return max(highest, tested)


def _payment_share(loan: Loan, rule: dict, income: Decimal, other: Decimal, first: bool) -> dict:
    percent = _limit(rule, "percent", first)
    higher = rule.get("higher_income")
    if higher and income >= higher["from"]:
        percent = max(percent, higher["percent"])
    counted = max(income - rule.get("income_deduct", 0), ZERO)
    allowed = to_cents(counted * percent / 100)
    test = rule.get("test", {})
    highest = _highest_payment(loan)
    payment = _tested_payment(loan, test)
    ok = payment + other <= allowed
    # A rate that stays the same for the whole term needs no test, but only the user knows that.
    if_fixed = not ok and "not_fixed" in test and not loan.rate_changes
    if_fixed = if_fixed and highest + other <= allowed
    return {
        "limit": round(percent, 1),
        "value": round(100 * (payment + other) / counted, 1) if counted else None,
        "ok": None if if_fixed else ok,
        "ok_if_fixed": if_fixed,
        "tested_payment": payment,
        "tested_higher": payment > highest,
        "highest_payment": max(allowed - other, ZERO),
    }


def _charge(rule: dict, base: Decimal, price: Decimal, months: int) -> Decimal:
    """A percentage of `base` and a fixed amount, with the limits that the rule has."""
    if not rule.get("price_from", ZERO) <= price < rule.get("price_below", price + 1):
        return ZERO
    percent = rule.get("percent", ZERO)
    if months < rule.get("short_years", 0) * 12:
        percent = rule["short_percent"]
    charge = to_cents(base * percent / 100 + rule.get("amount", 0))
    return min(charge, rule.get("maximum", charge))


def check(
    loan: Loan,
    code: str,
    *,
    home_price: Decimal | None = None,
    income: Decimal | None = None,
    other_loans: Decimal = ZERO,
    first_home: bool = False,
    one_off_fees: Decimal = ZERO,
    tax_percent: Decimal | None = None,
    today: date | None = None,
) -> dict:
    """Compare a loan with a country's rules and add up the money needed to buy.

    `ok` is None for a rule without a limit, when a number to compare is missing, or when it
    depends on the age of the borrowers. `tax_percent` replaces the country's tax on buying a home.
    """
    today = today or date.today()
    country = load(code)
    rules = {
        name: _in_force(rule, today) for name, rule in country.items() if isinstance(rule, dict)
    }

    for name, rule in rules.items():
        if home_price is not None and home_price < rule.get("exempt_below", 0):
            rules[name] = {key: rule[key] for key in _TEXT}

    found: dict[str, dict] = {name: {"ok": None} for name in rules}
    percent = _limit(rules["min_down_payment"], "percent", first_home)
    if percent is not None:
        found["min_down_payment"]["limit"] = percent
        if home_price is not None:
            needed = to_cents(home_price * percent / 100)
            down_payment = home_price - loan.principal
            found["min_down_payment"] |= {
                "value": round(100 * down_payment / home_price, 1),
                "needed": needed,
                "ok": down_payment >= needed,
            }
    years = rules["max_term"].get("years")
    if years is not None:
        found["max_term"] = {
            "limit": years,
            "value": loan.months,
            "ok": loan.months <= years * 12,
        }
        # A longer term may be only for younger borrowers.
        if rules["max_term"].get("years_at_any_age", years) * 12 < loan.months <= years * 12:
            found["max_term"] |= {"ok": None, "depends_on_age": True}
    share = rules["max_payment_share"]
    if "percent" in share:
        found["max_payment_share"]["limit"] = round(_limit(share, "percent", first_home), 1)
        if income is not None:
            found_share = _payment_share(loan, share, income, other_loans, first_home)
            found["max_payment_share"] |= found_share
    times = _limit(rules["max_debt_to_income"], "times", first_home)
    if times is not None:
        found["max_debt_to_income"]["limit"] = times
        if income is not None:
            found["max_debt_to_income"] |= {
                "value": round(loan.principal / (income * 12), 1),
                "highest_loan": to_cents(income * 12 * times),
                "ok": loan.principal <= income * 12 * times,
            }

    result = {
        "code": code,
        "name": country["name"],
        "currency": country["currency"],
        "checked": country["checked"],
        "income": income_kind(code),
        "limits": [
            {"id": name, **found[name], **{key: rule[key] for key in _TEXT}}
            for name, rule in rules.items()
        ],
        "other": [{key: rule[key] for key in _TEXT} for rule in country["other"]],
    }
    if home_price is not None:
        costs = rules["other_purchase_costs"]
        loan_tax = rules["loan_tax"]
        tax = rules["purchase_tax"]
        cash = {
            "down_payment": home_price - loan.principal,
            "purchase_tax": purchase_tax(tax, home_price, first_home)
            if tax_percent is None
            else to_cents(home_price * tax_percent / 100),
            "other_purchase_costs": _charge(costs, home_price, home_price, loan.months),
            "loan_tax": _charge(loan_tax, loan.principal, home_price, loan.months),
            "one_off_fees": one_off_fees,
        }
        result["cash"] = [{"id": name, "amount": amount} for name, amount in cash.items() if amount]
        result["cash_total"] = sum(cash.values(), ZERO)
        if "place" in tax and tax_percent is None:
            result["tax_place"] = tax["place"]
    return result

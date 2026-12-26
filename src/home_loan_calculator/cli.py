"""Command-line interface."""

import argparse
import csv
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict, fields, replace
from decimal import Decimal, InvalidOperation
from importlib.metadata import version
from typing import TextIO

from .loan import (
    CENT,
    MAX_MONTHS,
    ZERO,
    Installment,
    Loan,
    LoanError,
    annuity_payment,
    annuity_principal,
    annuity_term,
    to_cents,
)

# Mortgage insurance is charged while the loan is above this share of the home price.
INSURED_ABOVE = Decimal("0.80")

EPILOG = """\
Give any two of loan amount, term and payment; the third is calculated.

examples:
  homeloan --home-price 400000 --down-payment 20% --interest 6.5 --years 30
  homeloan --principal 320000 --interest 6.5 --payment 2500
  homeloan --payment 2000 --interest 6.5 --years 30
  homeloan --principal 320000 --interest 6.5 --years 30 --extra 300 --schedule
"""


def _number(text: str) -> Decimal:
    try:
        value = Decimal(text)
    except InvalidOperation:
        value = None
    if value is None or not value.is_finite():
        raise argparse.ArgumentTypeError(f"{text!r} is not a number (write 1234.56)")
    if value < 0:
        raise argparse.ArgumentTypeError("must not be negative")
    if value >= 10**12:
        raise argparse.ArgumentTypeError("is too large")
    return value


def _money(text: str) -> Decimal:
    return to_cents(_number(text))


def _positive_money(text: str) -> Decimal:
    value = _money(text)
    if value < CENT:
        raise argparse.ArgumentTypeError("must be at least 0.01")
    return value


def _months(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a whole number") from None
    if not 1 <= value <= MAX_MONTHS:
        raise argparse.ArgumentTypeError(f"must be between 1 and {MAX_MONTHS} months")
    return value


def _years(text: str) -> int:
    months = _number(text) * 12
    if months != int(months):
        raise argparse.ArgumentTypeError("must be a whole number of months, such as 30 or 7.5")
    return _months(str(int(months)))


def _down_payment(text: str) -> tuple[Decimal, bool]:
    """Return the number and whether it is a percentage."""
    if text.endswith("%"):
        return _number(text[:-1]), True
    return _money(text), False


def build_parser(
    parser_class: type[argparse.ArgumentParser] = argparse.ArgumentParser,
) -> argparse.ArgumentParser:
    parser = parser_class(
        prog="homeloan",
        description="Home loan calculator.",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {version('home-loan-calculator')}"
    )

    loan = parser.add_argument_group("loan")
    loan.add_argument(
        "--type",
        choices=["annuity", "diff"],
        default="annuity",
        help="annuity: equal payments (default); diff: equal principal parts, falling payments",
    )
    loan.add_argument(
        "--interest",
        type=_number,
        required=True,
        metavar="PERCENT",
        help="nominal yearly interest rate, such as 6.5",
    )
    amount = loan.add_mutually_exclusive_group()
    amount.add_argument("--principal", type=_positive_money, metavar="AMOUNT", help="loan amount")
    amount.add_argument(
        "--home-price",
        type=_positive_money,
        metavar="AMOUNT",
        help="price of the home; the loan is the price minus --down-payment",
    )
    loan.add_argument(
        "--down-payment",
        type=_down_payment,
        metavar="AMOUNT|PERCENT%",
        help="down payment, such as 80000 or 20%%; needs --home-price",
    )
    term = loan.add_mutually_exclusive_group()
    term.add_argument("--periods", type=_months, metavar="MONTHS", help="term in months")
    term.add_argument("--years", type=_years, dest="periods", metavar="YEARS", help="term in years")
    loan.add_argument(
        "--payment", type=_positive_money, metavar="AMOUNT", help="monthly payment (annuity only)"
    )
    loan.add_argument(
        "--extra",
        type=_money,
        default=ZERO,
        metavar="AMOUNT",
        help="extra paid towards the principal every month",
    )

    costs = parser.add_argument_group("other home costs")
    costs.add_argument(
        "--property-tax", type=_money, default=ZERO, metavar="AMOUNT", help="property tax per year"
    )
    costs.add_argument(
        "--insurance", type=_money, default=ZERO, metavar="AMOUNT", help="home insurance per year"
    )
    costs.add_argument(
        "--mortgage-insurance",
        type=_number,
        default=ZERO,
        metavar="PERCENT",
        help="yearly mortgage insurance (PMI) as a percentage of the original loan, charged "
        "while the balance is above 80%% of --home-price",
    )

    output = parser.add_argument_group("output")
    output.add_argument("--schedule", action="store_true", help="also print every payment")
    output.add_argument(
        "--format",
        choices=["text", "json", "csv"],
        default="text",
        help="text (default), json (everything) or csv (the payment schedule)",
    )
    return parser


def resolve_loan(args: argparse.Namespace) -> Loan:
    """Work out the missing value and return the complete loan."""
    principal = args.principal
    if args.down_payment and args.home_price is None:
        raise LoanError("--down-payment needs --home-price")
    if args.mortgage_insurance and args.home_price is None:
        raise LoanError("--mortgage-insurance needs --home-price")
    if args.home_price is not None:
        down, is_percent = args.down_payment or (ZERO, False)
        if is_percent:
            down = to_cents(args.home_price * down / 100)
        principal = args.home_price - down
        if principal < CENT:
            raise LoanError("the down payment must be smaller than the home price")

    payment, months = args.payment, args.periods
    if args.type == "diff":
        if payment is not None:
            raise LoanError("--payment cannot be used with --type diff: payments change monthly")
        if principal is None or months is None:
            raise LoanError("--type diff needs a loan amount and a term")
    elif sum(value is not None for value in (principal, payment, months)) != 2:
        raise LoanError("give exactly two of: loan amount, term, --payment")
    elif principal is None:
        principal = annuity_principal(payment, args.interest, months)
    elif months is None:
        months = annuity_term(principal, args.interest, payment)
    else:
        payment = annuity_payment(principal, args.interest, months)

    return Loan(principal, args.interest, months, args.type, payment, args.extra)


def summarize(args: argparse.Namespace, loan: Loan) -> dict:
    """Collect every reported figure, leaving out the ones that do not apply."""
    schedule = loan.schedule
    summary = {
        "type": loan.type,
        "principal": loan.principal,
        "annual_interest_percent": loan.annual_rate,
        "term_months": loan.months,
        "first_payment": schedule[0].payment,
        "last_payment": schedule[-1].payment,
        "total_interest": loan.total_interest,
        "total_paid": loan.total_paid,
    }
    if args.home_price is not None:
        summary["home_price"] = args.home_price
        summary["down_payment"] = args.home_price - loan.principal
    if loan.extra:
        regular = replace(loan, extra=ZERO)
        summary["extra_payment"] = loan.extra
        summary["repaid_in_months"] = len(schedule)
        summary["months_saved"] = len(regular.schedule) - len(schedule)
        summary["interest_saved"] = regular.total_interest - loan.total_interest

    tax, insurance = to_cents(args.property_tax / 12), to_cents(args.insurance / 12)
    premium, insured_months = ZERO, 0
    if args.mortgage_insurance:
        limit = args.home_price * INSURED_ABOVE
        opening = [loan.principal, *(row.balance for row in schedule[:-1])]
        insured_months = sum(balance > limit for balance in opening)
        if insured_months:
            premium = to_cents(loan.principal * args.mortgage_insurance / 1200)
    if tax or insurance or args.mortgage_insurance:
        summary["monthly_property_tax"] = tax
        summary["monthly_insurance"] = insurance
        summary["monthly_mortgage_insurance"] = premium
        summary["mortgage_insurance_months"] = insured_months
        summary["first_month_total"] = schedule[0].payment + tax + insurance + premium
    return summary


def _term(months: int) -> str:
    years, rest = divmod(months, 12)
    parts = [
        f"{count} {unit}{'' if count == 1 else 's'}"
        for count, unit in ((years, "year"), (rest, "month"))
        if count
    ]
    return " ".join(parts) or "0 months"


def summary_rows(summary: dict) -> list[tuple[str, str]]:
    """Label and format the figures for people."""
    rows: list[tuple[str, object]] = []
    if "home_price" in summary:
        rows += [
            ("Home price", summary["home_price"]),
            ("Down payment", summary["down_payment"]),
        ]
    rows += [
        ("Loan amount", summary["principal"]),
        ("Interest rate", f"{summary['annual_interest_percent']:f}%"),
        ("Term", _term(summary["term_months"])),
    ]
    first_label = "Monthly payment" if summary["type"] == "annuity" else "First payment"
    if "extra_payment" in summary:
        first_label += " with extra"
    rows += [
        (first_label, summary["first_payment"]),
        ("Last payment", summary["last_payment"]),
        ("Total interest", summary["total_interest"]),
        ("Total paid", summary["total_paid"]),
    ]
    if "extra_payment" in summary:
        rows += [
            ("Extra per month", summary["extra_payment"]),
            ("Repaid in", _term(summary["repaid_in_months"])),
            ("Time saved", _term(summary["months_saved"])),
            ("Interest saved", summary["interest_saved"]),
        ]
    if "first_month_total" in summary:
        months = summary["mortgage_insurance_months"]
        rows += [
            ("Property tax / month", summary["monthly_property_tax"]),
            ("Insurance / month", summary["monthly_insurance"]),
        ]
        if months:
            rows += [
                ("Mortgage insurance / month", summary["monthly_mortgage_insurance"]),
                ("Mortgage insurance ends after", _term(months)),
            ]
        rows.append(("Total for first month", summary["first_month_total"]))

    return [
        (label, f"{value:,.2f}" if isinstance(value, Decimal) else str(value))
        for label, value in rows
    ]


def render_summary(summary: dict) -> str:
    cells = summary_rows(summary)
    width = max(len(value) for _, value in cells)
    return "\n".join(f"{label:<30}{value:>{width}}" for label, value in cells)


def render_schedule(schedule: Sequence[Installment]) -> str:
    columns = [field.name for field in fields(Installment)]
    lines = [f"{columns[0]:>5}" + "".join(f"{name:>16}" for name in columns[1:])]
    for row in schedule:
        amounts = (getattr(row, name) for name in columns[1:])
        lines.append(f"{row.month:>5}" + "".join(f"{amount:>16,.2f}" for amount in amounts))
    return "\n".join(lines)


def write_csv(schedule: Sequence[Installment], file: TextIO) -> None:
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(field.name for field in fields(Installment))
    writer.writerows(asdict(row).values() for row in schedule)


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        loan = resolve_loan(args)
    except LoanError as error:
        parser.error(str(error))

    if args.format == "csv":
        write_csv(loan.schedule, sys.stdout)
    elif args.format == "json":
        result = summarize(args, loan)
        if args.schedule:
            result["schedule"] = [asdict(row) for row in loan.schedule]
        print(json.dumps(result, indent=2, default=float))
    else:
        print(render_summary(summarize(args, loan)))
        if args.schedule:
            print()
            print(render_schedule(loan.schedule))
    return 0

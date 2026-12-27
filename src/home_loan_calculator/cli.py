"""Command-line interface."""

import argparse
import csv
import json
import sys
from collections.abc import Callable, Sequence
from dataclasses import asdict, fields
from decimal import Decimal
from importlib.metadata import version
from typing import TextIO

from .loan import CENT, MAX_MONTHS, ZERO, Installment, Loan, LoanError, to_cents
from .mortgage import resolve_loan, summarize
from .parsing import parse_amount, parse_decimal

EPILOG = """\
Give any two of loan amount, term and payment; the third is calculated.

examples:
  homeloan --home-price 400000 --down-payment 20% --interest 6.5 --years 30
  homeloan --principal 320000 --interest 6.5 --payment 2500
  homeloan --payment 2000 --interest 6.5 --years 30
  homeloan --principal 320000 --interest 6.5 --years 30 --extra 300 --schedule
  homeloan --principal 320000 --interest 3 --years 20 --rate-change-after 10 --later-rate 6
"""


def _number(text: str, parse: Callable[[str], Decimal] = parse_decimal) -> Decimal:
    try:
        value = parse(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from None
    if value >= 10**12:
        raise argparse.ArgumentTypeError("is too large")
    return value


def _money(text: str) -> Decimal:
    return to_cents(_number(text, parse_amount))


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
    whole = round(months)
    # 22.67 years is 22 years 8 months.
    if abs(months - whole) > Decimal("0.06"):
        raise argparse.ArgumentTypeError("must come to whole months, such as 30, 7.5 or 22.67")
    if not 1 <= whole <= MAX_MONTHS:
        raise argparse.ArgumentTypeError(f"must be between 1 month and {MAX_MONTHS // 12} years")
    return whole


def _down_payment(text: str) -> tuple[Decimal, bool]:
    """Return the number and whether it is a percentage."""
    if text.rstrip().endswith("%"):
        return _number(text), True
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

    loan.add_argument(
        "--rate-change-after",
        type=_years,
        metavar="YEARS",
        help="years until the interest rate changes to --later-rate",
    )
    loan.add_argument(
        "--later-rate",
        type=_number,
        metavar="PERCENT",
        help="yearly interest rate after the change",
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

    fees = parser.add_argument_group("fees")
    fees.add_argument(
        "--fee", type=_money, default=ZERO, metavar="AMOUNT", help="one-off fees, paid at the start"
    )
    fees.add_argument(
        "--fee-percent",
        type=_number,
        default=ZERO,
        metavar="PERCENT",
        help="one-off fee as a percentage of the loan; adds to --fee",
    )
    fees.add_argument(
        "--fee-monthly", type=_money, default=ZERO, metavar="AMOUNT", help="fee every month"
    )
    fees.add_argument(
        "--fee-yearly",
        type=_money,
        default=ZERO,
        metavar="AMOUNT",
        help="fee for every year the loan has started",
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


def calculate(args: argparse.Namespace, *, include_schedule: bool = False) -> tuple[Loan, dict]:
    """Turn parsed options into the loan and its summary."""
    down_payment, is_percent = args.down_payment or (ZERO, False)
    if is_percent and args.home_price is not None:
        down_payment = to_cents(args.home_price * down_payment / 100)
    loan = resolve_loan(
        interest=args.interest,
        type=args.type,
        principal=args.principal,
        home_price=args.home_price,
        down_payment=down_payment,
        months=args.periods,
        payment=args.payment,
        extra=args.extra,
        rate_change_after=args.rate_change_after,
        later_rate=args.later_rate,
    )
    return loan, summarize(
        loan,
        home_price=args.home_price,
        property_tax=args.property_tax,
        insurance=args.insurance,
        mortgage_insurance=args.mortgage_insurance,
        fee=args.fee,
        fee_percent=args.fee_percent,
        fee_monthly=args.fee_monthly,
        fee_yearly=args.fee_yearly,
        include_schedule=include_schedule,
    )


def _term(months: int) -> str:
    years, rest = divmod(months, 12)
    parts = [
        f"{count} {unit}{'' if count == 1 else 's'}"
        for count, unit in ((years, "year"), (rest, "month"))
        if count
    ]
    return " ".join(parts) or "0 months"


def render_summary(summary: dict) -> str:
    rows: list[tuple[str, object]] = []
    extra = summary["extra_payment"]
    if "home_price" in summary:
        rows += [
            ("Home price", summary["home_price"]),
            ("Down payment", summary["down_payment"]),
        ]
    first_label = "Monthly payment" if summary["type"] == "annuity" else "First payment"
    rows += [
        ("Loan amount", summary["principal"]),
        ("Interest rate", f"{summary['annual_interest_percent']:f}%"),
        ("Term", _term(summary["term_months"])),
        (f"{first_label} with extra" if extra else first_label, summary["first_payment"]),
    ]
    if "rate_change_after_months" in summary:
        rows += [
            ("Rate changes after", _term(summary["rate_change_after_months"])),
            ("New interest rate", f"{summary['later_interest_percent']:f}%"),
        ]
        if summary["payment_after_rate_change"] is not None:
            rows.append(("First payment after change", summary["payment_after_rate_change"]))
    rows += [
        ("Last payment", summary["last_payment"]),
        ("Total interest", summary["total_interest"]),
        ("Total paid on the loan", summary["total_paid"]),
    ]
    if "total_fees" in summary:
        if summary["one_off_fees"]:
            rows.append(("One-off fees", summary["one_off_fees"]))
        if summary["regular_fees"]:
            rows.append(("Regular fees in total", summary["regular_fees"]))
        rows.append(("Total cost with fees", summary["total_cost"]))
    if extra:
        rows.append(("Extra per month", extra))
    if extra or summary["repaid_in_months"] != summary["term_months"]:
        rows.append(("Repaid in", _term(summary["repaid_in_months"])))
    if extra:
        rows += [
            ("Time saved", _term(summary["months_saved"])),
            ("Interest saved", summary["interest_saved"]),
        ]
    if summary["monthly_home_costs"]:
        rows += [
            ("Property tax / month", summary["monthly_property_tax"]),
            ("Insurance / month", summary["monthly_insurance"]),
        ]
        if summary["mortgage_insurance_months"]:
            rows += [
                ("Mortgage insurance / month", summary["monthly_mortgage_insurance"]),
                ("Mortgage insurance ends after", _term(summary["mortgage_insurance_months"])),
            ]
    if summary.get("monthly_fees"):
        rows.append(("Regular fees / month", summary["monthly_fees"]))
    if summary["monthly_home_costs"] or summary.get("monthly_fees"):
        rows.append(("Total for first month", summary["first_month_total"]))

    cells = [
        (label, f"{value:,.2f}" if isinstance(value, Decimal) else str(value))
        for label, value in rows
    ]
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
        loan, summary = calculate(args, include_schedule=args.schedule)
    except LoanError as error:
        parser.error(str(error))

    if args.format == "csv":
        write_csv(loan.schedule, sys.stdout)
    elif args.format == "json":
        print(json.dumps(summary, indent=2, default=float))
    else:
        print(render_summary(summary))
        if args.schedule:
            print()
            print(render_schedule(loan.schedule))
    return 0

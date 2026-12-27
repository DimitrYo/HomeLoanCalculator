"""Command-line interface."""

import argparse
import contextlib
import csv
import json
import sys
from collections.abc import Callable, Sequence
from dataclasses import asdict, fields
from decimal import Decimal
from functools import wraps
from importlib.metadata import version
from typing import TextIO, TypeVar

from . import countries
from .loan import CENT, MAX_MONTHS, ZERO, Installment, Loan, LoanError, RateChange, to_cents
from .messages import UserError
from .mortgage import resolve_loan, summarize
from .parsing import parse_amount, parse_decimal

T = TypeVar("T")

EPILOG = """\
Give any two of loan amount, term and payment; the third is calculated.

examples:
  homeloan --home-price 400000 --down-payment 20% --interest 6.5 --years 30
  homeloan --principal 320000 --interest 6.5 --payment 2500
  homeloan --payment 2000 --interest 6.5 --years 30
  homeloan --principal 320000 --interest 6.5 --years 30 --extra 300 --schedule
  homeloan --principal 320000 --interest 3 --years 20 --rate-change-after 10 --later-rate 6
"""


def _option(read: Callable[[str], T]) -> Callable[[str], T]:
    """Let argparse show the errors of `read`."""

    @wraps(read)
    def wrapper(text: str) -> T:
        try:
            return read(text)
        except UserError as error:
            raise argparse.ArgumentTypeError(str(error)) from error

    return wrapper


def _read(text: str, parse: Callable[[str], Decimal]) -> Decimal:
    value = parse(text)
    if value >= 10**12:
        raise UserError("is too large")
    return value


@_option
def _number(text: str) -> Decimal:
    return _read(text, parse_decimal)


@_option
def _money(text: str) -> Decimal:
    return to_cents(_read(text, parse_amount))


@_option
def _positive_money(text: str) -> Decimal:
    value = to_cents(_read(text, parse_amount))
    if value < CENT:
        raise UserError("must be at least 0.01")
    return value


@_option
def _months(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        raise UserError('"{text}" is not a whole number', text=text) from None
    if not 1 <= value <= MAX_MONTHS:
        raise UserError("must be between 1 and 1200 months")
    return value


@_option
def _years(text: str) -> int:
    months = _read(text, parse_decimal) * 12
    whole = round(months)
    # 22.67 years is 22 years 8 months.
    if abs(months - whole) > Decimal("0.06"):
        raise UserError("must come to whole months, such as 30, 7.5 or 22.67")
    if not 1 <= whole <= MAX_MONTHS:
        raise UserError("must be between 1 month and 100 years")
    return whole


@_option
def _down_payment(text: str) -> tuple[Decimal, bool]:
    """Return the number and whether it is a percentage."""
    if text.rstrip().endswith("%"):
        return _read(text, parse_decimal), True
    return to_cents(_read(text, parse_amount)), False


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

    for suffix, change in ("", "the"), ("-2", "a second"):
        loan.add_argument(
            f"--rate-change-after{suffix}",
            type=_years,
            metavar="YEARS",
            help=f"years from the start until the interest rate changes to --later-rate{suffix}",
        )
        loan.add_argument(
            f"--later-rate{suffix}",
            type=_number,
            metavar="PERCENT",
            help=f"yearly interest rate after {change} change",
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

    rules = parser.add_argument_group("rules of a country")
    rules.add_argument(
        "--country",
        type=str.upper,
        choices=countries.CODES,
        metavar="CODE",
        help="check the loan against the rules of an EU country or Ukraine, such as AT or UA",
    )
    rules.add_argument(
        "--income",
        type=_positive_money,
        metavar="AMOUNT",
        help="your income per month: net, or gross in countries that count gross income",
    )
    rules.add_argument(
        "--other-loans",
        type=_money,
        default=ZERO,
        metavar="AMOUNT",
        help="what you pay per month for other loans",
    )
    rules.add_argument(
        "--first-home",
        choices=["no", "yes"],
        default="no",
        help="yes if you have never owned a home (default: no)",
    )
    rules.add_argument(
        "--purchase-tax",
        type=_number,
        metavar="PERCENT",
        help="tax on buying a home where you live, if it differs from the country's usual rate",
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


def _rate_changes(args: argparse.Namespace) -> tuple[RateChange, ...]:
    changes = []
    for suffix in ("", "_2"):
        after = getattr(args, f"rate_change_after{suffix}")
        rate = getattr(args, f"later_rate{suffix}")
        if after is None and rate is None:
            continue
        if suffix and not changes:
            raise LoanError("enter the first change before the second", "rate_change_after")
        if rate is None:
            raise LoanError("also enter the new interest rate", f"later_rate{suffix}")
        if after is None:
            raise LoanError(
                "also enter when the interest rate changes", f"rate_change_after{suffix}"
            )
        changes.append((after, rate))
    return tuple(changes)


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
        rate_changes=_rate_changes(args),
    )
    summary = summarize(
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
    if args.country:
        summary["country"] = countries.check(
            loan,
            args.country,
            home_price=args.home_price,
            income=args.income,
            other_loans=args.other_loans,
            first_home=args.first_home == "yes",
            one_off_fees=summary.get("one_off_fees", ZERO),
            tax_percent=args.purchase_tax,
        )
    return loan, summary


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
    for change in summary.get("rate_changes", ()):
        rows += [
            ("Rate changes after", _term(change["after_months"])),
            ("New interest rate", f"{change['interest_percent']:f}%"),
        ]
        if change["payment"] is not None:
            rows.append(("First payment after change", change["payment"]))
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


def render_country(result: dict) -> str:
    lines = [f"Rules in {result['name']}, checked on {result['checked']}. Not legal advice."]
    for limit in result["limits"]:
        verdict = {True: "ok", False: "OUTSIDE", None: "info"}[limit["ok"]]
        lines.append(f"[{verdict}] {limit['summary']['en']}")
    if "cash" in result:
        place = f" (tax as in {result['tax_place']['en']})" if "tax_place" in result else ""
        lines += ["", f"Money you need to buy, about{place}"]
        lines += [
            f"{item['id'].replace('_', ' ').capitalize():<30}{item['amount']:>16,.2f}"
            for item in result["cash"]
        ]
        lines.append(f"{'Total':<30}{result['cash_total']:>16,.2f}")
    return "\n".join(lines)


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
    about_rules = args.income, args.other_loans, args.purchase_tax, args.first_home == "yes"
    if not args.country and any(about_rules):
        parser.error(
            "--income, --other-loans, --purchase-tax and --first-home need --country, such as AT"
        )
    # Redirected output may use an old encoding, without some letters of the rules.
    with contextlib.suppress(AttributeError):
        sys.stdout.reconfigure(errors="replace")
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
        if "country" in summary:
            print()
            print(render_country(summary["country"]))
        if args.schedule:
            print()
            print(render_schedule(loan.schedule))
    return 0

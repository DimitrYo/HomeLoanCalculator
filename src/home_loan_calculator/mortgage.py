"""Home purchase rules: from what a person knows to a loan and the figures worth reporting."""

from dataclasses import asdict, replace
from decimal import Decimal

from .loan import (
    CENT,
    ZERO,
    Loan,
    LoanError,
    LoanType,
    annuity_principal,
    annuity_term,
    to_cents,
)

# Mortgage insurance is charged while the loan is above this share of the home price.
INSURED_ABOVE = Decimal("0.80")


def resolve_loan(
    *,
    interest: Decimal,
    type: LoanType = "annuity",
    principal: Decimal | None = None,
    home_price: Decimal | None = None,
    down_payment: Decimal = ZERO,
    months: int | None = None,
    payment: Decimal | None = None,
    extra: Decimal = ZERO,
    rate_change_after: int | None = None,
    later_rate: Decimal | None = None,
) -> Loan:
    """Work out the missing one of loan amount, term and payment.

    When the rate changes later, `payment` is the payment before the change.
    """
    if home_price is not None:
        if principal is not None:
            raise LoanError("give a loan amount or a home price, not both", "home_price")
        principal = home_price - down_payment
        if principal < CENT:
            raise LoanError("the down payment must be smaller than the home price", "down_payment")
    elif down_payment:
        raise LoanError("a down payment needs a home price", "home_price")

    if type == "diff":
        if payment is not None:
            raise LoanError("falling payments cannot have a fixed monthly payment", "payment")
        if principal is None or months is None:
            raise LoanError("falling payments need a loan amount and a term")
    elif sum(value is not None for value in (principal, payment, months)) != 2:
        raise LoanError("give exactly two of these: loan amount, term, monthly payment")
    elif principal is None:
        principal = annuity_principal(payment, interest, months)
        if principal < CENT:
            raise LoanError("this payment is too small to repay any loan", "payment")
    elif months is None:
        if rate_change_after is not None or later_rate is not None:
            raise LoanError(
                "a rate change needs the term: the new payment depends on the months left",
                "rate_change_after",
            )
        try:
            months = annuity_term(principal, interest, payment)
        except LoanError as error:
            if not extra:
                raise
            hint = "this leaves out the extra payment, so add it to the monthly payment instead"
            raise LoanError(f"{error}; {hint}", error.field) from None

    return Loan(principal, interest, months, type, payment, extra, rate_change_after, later_rate)


def summarize(
    loan: Loan,
    *,
    home_price: Decimal | None = None,
    property_tax: Decimal = ZERO,
    insurance: Decimal = ZERO,
    mortgage_insurance: Decimal = ZERO,
    fee: Decimal = ZERO,
    fee_percent: Decimal = ZERO,
    fee_monthly: Decimal = ZERO,
    fee_yearly: Decimal = ZERO,
    include_schedule: bool = False,
) -> dict:
    """Every figure the program reports. This is also the JSON output.

    `property_tax` and `insurance` are yearly amounts; `mortgage_insurance` is a yearly
    percentage of the original loan. `fee` and `fee_percent` (of the original loan) are paid
    once, at the start. `fee_yearly` is paid for every year the loan has started.
    """
    schedule = loan.schedule
    first = schedule[0]
    regular = replace(loan, extra=ZERO) if loan.extra else loan

    monthly_tax, monthly_insurance = to_cents(property_tax / 12), to_cents(insurance / 12)
    premium, insured_months = ZERO, 0
    if mortgage_insurance:
        if home_price is None:
            raise LoanError("mortgage insurance needs a home price", "home_price")
        opening = [loan.principal, *(row.balance for row in schedule[:-1])]
        insured_months = sum(balance > home_price * INSURED_ABOVE for balance in opening)
        if insured_months:
            premium = to_cents(loan.principal * mortgage_insurance / 1200)
    home_costs = monthly_tax + monthly_insurance + premium

    if fee_percent >= 100:
        raise LoanError("the fee must be less than 100% of the loan", "fee_percent")
    percent_fee = to_cents(loan.principal * fee_percent / 100)
    years_started = -(-len(schedule) // 12)
    regular_fees = fee_monthly * len(schedule) + fee_yearly * years_started
    total_fees = fee + percent_fee + regular_fees
    monthly_fees = fee_monthly + to_cents(fee_yearly / 12)

    summary = {
        "type": loan.type,
        "principal": loan.principal,
        "annual_interest_percent": loan.annual_rate,
        "term_months": loan.months,
        "repaid_in_months": len(schedule),
        "first_payment": first.payment,
        "last_payment": schedule[-1].payment,
        "total_interest": loan.total_interest,
        "total_paid": loan.total_paid,
        "extra_payment": loan.extra,
        "months_saved": len(regular.schedule) - len(schedule),
        "interest_saved": regular.total_interest - loan.total_interest,
        "monthly_property_tax": monthly_tax,
        "monthly_insurance": monthly_insurance,
        "monthly_mortgage_insurance": premium,
        "mortgage_insurance_months": insured_months,
        "monthly_home_costs": home_costs,
        "first_month_total": first.payment + home_costs + monthly_fees,
    }
    if total_fees:
        summary |= {
            "fixed_fee": fee,
            "percent_fee": percent_fee,
            "one_off_fees": fee + percent_fee,
            # Like the taxes, a twelfth of the yearly fee every month.
            "monthly_fees": monthly_fees,
            "fee_years": years_started,
            "regular_fees": regular_fees,
            "total_fees": total_fees,
            "total_cost": loan.total_paid + total_fees,
        }
    if loan.rate_change_after is not None:
        summary["rate_change_after_months"] = loan.rate_change_after
        summary["later_interest_percent"] = loan.later_rate
        # None when extra payments repay the loan before the rate changes.
        summary["payment_after_rate_change"] = next(
            (row.payment for row in schedule[loan.rate_change_after :]), None
        )
    if home_price is not None:
        down_payment = home_price - loan.principal
        summary["home_price"] = home_price
        summary["down_payment"] = down_payment
        summary["down_payment_percent"] = round(100 * down_payment / home_price, 1)
    if include_schedule:
        summary["schedule"] = [asdict(row) for row in schedule]
        if loan.extra:
            summary["balances_without_extra"] = [row.balance for row in regular.schedule]
    return summary

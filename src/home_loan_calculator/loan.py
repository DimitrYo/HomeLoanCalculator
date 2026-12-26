"""Loan maths. Amounts are Decimals rounded to cents; interest rates are yearly percentages."""

from dataclasses import dataclass
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from functools import cached_property
from typing import Literal

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
MAX_MONTHS = 1200

LoanType = Literal["annuity", "diff"]


class LoanError(ValueError):
    """The loan cannot exist or can never be repaid with the given numbers."""


def to_cents(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, ROUND_HALF_UP)


def monthly_rate(annual_rate: Decimal) -> Decimal:
    return annual_rate / 1200


def _payment_factor(annual_rate: Decimal, months: int) -> Decimal:
    """Monthly payment per unit of principal."""
    rate = monthly_rate(annual_rate)
    if rate == 0:
        return Decimal(1) / months
    growth = (1 + rate) ** months
    return rate * growth / (growth - 1)


def annuity_payment(principal: Decimal, annual_rate: Decimal, months: int) -> Decimal:
    """Fixed monthly payment that repays `principal` in `months`."""
    return max(to_cents(principal * _payment_factor(annual_rate, months)), CENT)


def annuity_principal(payment: Decimal, annual_rate: Decimal, months: int) -> Decimal:
    """Largest loan that `payment` a month repays in `months`."""
    return (payment / _payment_factor(annual_rate, months)).quantize(CENT, ROUND_DOWN)


def annuity_term(principal: Decimal, annual_rate: Decimal, payment: Decimal) -> int:
    """Number of months needed to repay `principal` with `payment` a month."""
    rate = monthly_rate(annual_rate)
    interest = to_cents(principal * rate)
    if payment <= interest:
        raise LoanError(
            f"a payment of {payment:,.2f} never repays this loan: "
            f"the first month's interest alone is {interest:,.2f}"
        )
    balance = principal
    for month in range(1, MAX_MONTHS + 1):
        balance += to_cents(balance * rate) - payment
        if balance <= 0:
            return month
    raise LoanError(f"a payment of {payment:,.2f} takes more than {MAX_MONTHS // 12} years")


@dataclass(frozen=True, slots=True)
class Installment:
    """One month of the schedule. `payment` includes `extra`."""

    month: int
    payment: Decimal
    principal: Decimal
    interest: Decimal
    extra: Decimal
    balance: Decimal


@dataclass(frozen=True)
class Loan:
    """A fully specified loan.

    `type` is "annuity" (equal payments) or "diff" (equal principal parts, falling payments).
    `payment` overrides the calculated annuity payment. `extra` is paid towards the
    principal every month, on top of the regular payment.
    """

    principal: Decimal
    annual_rate: Decimal
    months: int
    type: LoanType = "annuity"
    payment: Decimal | None = None
    extra: Decimal = ZERO

    def __post_init__(self) -> None:
        if self.principal < CENT:
            raise LoanError("the loan amount must be at least 0.01")
        if not 1 <= self.months <= MAX_MONTHS:
            raise LoanError(f"the term must be between 1 and {MAX_MONTHS} months")
        if self.annual_rate < 0 or self.extra < 0:
            raise LoanError("interest and extra payments cannot be negative")

    @cached_property
    def schedule(self) -> tuple[Installment, ...]:
        rate = monthly_rate(self.annual_rate)
        fixed_payment = self.payment or annuity_payment(
            self.principal, self.annual_rate, self.months
        )
        fixed_principal = max(to_cents(self.principal / self.months), CENT)

        balance = self.principal
        rows = []
        for month in range(1, self.months + 1):
            interest = to_cents(balance * rate)
            part = fixed_principal if self.type == "diff" else fixed_payment - interest
            # The last payment clears whatever rounding to cents left over.
            if month == self.months or part > balance:
                part = balance
            extra = min(self.extra, balance - part)
            balance -= part + extra
            rows.append(Installment(month, part + interest + extra, part, interest, extra, balance))
            if balance == 0:
                break
        return tuple(rows)

    @property
    def total_interest(self) -> Decimal:
        return sum((row.interest for row in self.schedule), ZERO)

    @property
    def total_paid(self) -> Decimal:
        return self.principal + self.total_interest

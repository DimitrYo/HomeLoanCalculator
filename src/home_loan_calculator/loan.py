"""Loan maths. Amounts are Decimals rounded to cents; interest rates are yearly percentages."""

from dataclasses import dataclass
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal, localcontext
from functools import cached_property
from typing import Literal

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
MAX_MONTHS = 1200
# The last payment may exceed the regular one by at most this factor because of rounding.
LARGEST_LAST_PAYMENT = Decimal("1.1")

LoanType = Literal["annuity", "diff"]


class LoanError(ValueError):
    """The loan cannot exist or can never be repaid with the given numbers.

    `field` names the input to correct, when there is one.
    """

    def __init__(self, message: str, field: str | None = None) -> None:
        super().__init__(message)
        self.field = field


def to_cents(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, ROUND_HALF_UP)


def monthly_interest(balance: Decimal, annual_rate: Decimal) -> Decimal:
    # Multiply first: dividing first would round exact half cents down.
    return to_cents(balance * annual_rate / 1200)


@dataclass(frozen=True, slots=True)
class Installment:
    """One month of the schedule. `payment` includes `extra`."""

    month: int
    payment: Decimal
    principal: Decimal
    interest: Decimal
    extra: Decimal
    balance: Decimal


def _payment_factor(annual_rate: Decimal, months: int) -> Decimal:
    """Monthly payment per unit of principal."""
    with localcontext(prec=60):
        rate = annual_rate / 1200
        if rate < Decimal("1e-20"):
            return Decimal(1) / months
        growth = (1 + rate) ** months
        return rate * growth / (growth - 1)


def _build_schedule(
    principal: Decimal,
    annual_rate: Decimal,
    months: int,
    *,
    payment: Decimal | None = None,
    extra: Decimal = ZERO,
    rate_change_after: int | None = None,
    later_rate: Decimal = ZERO,
) -> tuple[Installment, ...]:
    """Equal payments of `payment`, or equal principal parts when it is None."""
    fixed_principal = max(to_cents(principal / months), CENT)
    balance = principal
    rows = []
    for month in range(1, months + 1):
        if month - 1 == rate_change_after:
            annual_rate = later_rate
            if payment is not None:
                payment = annuity_payment(balance, annual_rate, months - rate_change_after)
        interest = monthly_interest(balance, annual_rate)
        part = fixed_principal if payment is None else payment - interest
        # The last payment clears whatever rounding to cents left over.
        if month == months or part > balance:
            part = balance
        extra_part = min(extra, balance - part)
        balance -= part + extra_part
        rows.append(
            Installment(month, part + interest + extra_part, part, interest, extra_part, balance)
        )
        if balance == 0:
            break
    return tuple(rows)


def _repays_evenly(principal: Decimal, annual_rate: Decimal, months: int, payment: Decimal) -> bool:
    """Whether rounding to cents leaves no oversized last payment."""
    last = _build_schedule(principal, annual_rate, months, payment=payment)[-1]
    return last.payment <= payment * LARGEST_LAST_PAYMENT


def annuity_payment(principal: Decimal, annual_rate: Decimal, months: int) -> Decimal:
    """Fixed monthly payment that repays `principal` in `months`."""
    payment = max(to_cents(principal * _payment_factor(annual_rate, months)), CENT)
    # Over long terms at high rates, half a cent a month grows into a huge last payment.
    while not _repays_evenly(principal, annual_rate, months, payment):
        payment += CENT
    return payment


def annuity_principal(payment: Decimal, annual_rate: Decimal, months: int) -> Decimal:
    """Loan that `payment` a month repays in `months`."""
    factor = _payment_factor(annual_rate, months)
    principal = (payment / factor).quantize(CENT, ROUND_DOWN)
    step = CENT
    while principal > 0 and not _repays_evenly(principal, annual_rate, months, payment):
        principal -= step
        step *= 2
    return max(principal, ZERO)


def annuity_term(principal: Decimal, annual_rate: Decimal, payment: Decimal) -> int:
    """Number of months needed to repay `principal` with `payment` a month."""
    _check_payment(principal, annual_rate, payment)
    schedule = _build_schedule(principal, annual_rate, MAX_MONTHS, payment=payment)
    if schedule[-1].payment > payment:
        raise LoanError(
            f"a payment of {payment:,.2f} takes more than {MAX_MONTHS // 12} years", "payment"
        )
    return len(schedule)


def _check_payment(principal: Decimal, annual_rate: Decimal, payment: Decimal) -> None:
    interest = monthly_interest(principal, annual_rate)
    if payment <= interest:
        raise LoanError(
            f"a payment of {payment:,.2f} never repays this loan: "
            f"the first month's interest alone is {interest:,.2f}",
            "payment",
        )


@dataclass(frozen=True)
class Loan:
    """A fully specified loan. Amounts are Decimals in whole cents.

    `type` is "annuity" (equal payments) or "diff" (equal principal parts, falling payments).
    `payment` overrides the calculated annuity payment; if it is too low to repay the loan in
    `months`, the last payment clears the rest. `extra` is paid towards the principal every
    month, on top of the regular payment.

    From the month after `rate_change_after` the rate is `later_rate`. Equal payments are then
    worked out again from the balance and the months left.
    """

    principal: Decimal
    annual_rate: Decimal
    months: int
    type: LoanType = "annuity"
    payment: Decimal | None = None
    extra: Decimal = ZERO
    rate_change_after: int | None = None
    later_rate: Decimal | None = None

    def __post_init__(self) -> None:
        for name in ("principal", "annual_rate", "payment", "extra", "later_rate"):
            value = getattr(self, name)
            if name in ("payment", "later_rate") and value is None:
                continue
            if not isinstance(value, Decimal):
                raise TypeError(f'{name} must be a Decimal, such as Decimal("1234.56")')
            if not value.is_finite():
                raise LoanError(f"{name} must be a finite number", name)
            if name not in ("annual_rate", "later_rate") and value != to_cents(value):
                raise LoanError(f"{name} must be in whole cents", name)
        if self.type not in ("annuity", "diff"):
            raise LoanError('the type must be "annuity" or "diff"', "type")
        if self.principal < CENT:
            raise LoanError("the loan amount must be at least 0.01", "principal")
        if not 1 <= self.months <= MAX_MONTHS:
            raise LoanError(f"the term must be between 1 and {MAX_MONTHS} months", "months")
        if self.annual_rate < 0:
            raise LoanError("the interest rate cannot be negative", "annual_rate")
        if self.later_rate is None and self.rate_change_after is not None:
            raise LoanError("also enter the new interest rate", "later_rate")
        if self.later_rate is not None:
            if self.rate_change_after is None:
                raise LoanError("also enter when the interest rate changes", "rate_change_after")
            if self.later_rate < 0:
                raise LoanError("the interest rate cannot be negative", "later_rate")
            if not 1 <= self.rate_change_after < self.months:
                raise LoanError("the rate must change before the loan ends", "rate_change_after")
        if self.extra < 0:
            raise LoanError("the extra payment cannot be negative", "extra")
        if self.payment is not None:
            if self.type == "diff":
                raise LoanError("falling payments cannot have a fixed monthly payment", "payment")
            _check_payment(self.principal, self.annual_rate, self.payment)

    @cached_property
    def schedule(self) -> tuple[Installment, ...]:
        payment = self.payment
        if self.type == "annuity" and payment is None:
            payment = annuity_payment(self.principal, self.annual_rate, self.months)
        return _build_schedule(
            self.principal,
            self.annual_rate,
            self.months,
            payment=payment,
            extra=self.extra,
            rate_change_after=self.rate_change_after,
            later_rate=self.later_rate,
        )

    @property
    def total_interest(self) -> Decimal:
        return sum((row.interest for row in self.schedule), ZERO)

    @property
    def total_paid(self) -> Decimal:
        return self.principal + self.total_interest

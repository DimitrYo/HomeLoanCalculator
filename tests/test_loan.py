from decimal import Decimal as D

import pytest

from home_loan_calculator import (
    Loan,
    LoanError,
    annuity_payment,
    annuity_principal,
    annuity_term,
)


def test_annuity_payment_matches_published_value():
    # 200,000 at 6.5% for 30 years: the example in Wikipedia's "Mortgage calculator" article.
    assert annuity_payment(D(200000), D("6.5"), 360) == D("1264.14")


def test_zero_interest():
    loan = Loan(D(1200), D(0), 12)
    assert annuity_payment(D(1200), D(0), 12) == D(100)
    assert annuity_principal(D(100), D(0), 12) == D(1200)
    assert annuity_term(D(1200), D(0), D(100)) == 12
    assert loan.total_interest == 0


def test_principal_and_payment_are_inverse():
    principal = annuity_principal(D("1264.14"), D("6.5"), 360)
    assert abs(principal - 200000) < 1


def test_payment_that_never_repays_the_loan():
    with pytest.raises(LoanError, match="never repays"):
        annuity_term(D(1000), D(12), D(10))


def test_payment_that_takes_too_long():
    with pytest.raises(LoanError, match="more than 100 years"):
        annuity_term(D(1000000), D(0), D("0.01"))


def test_term_counts_only_the_real_last_payment():
    # The original script charged a full 24th payment and reported 52,000 overpaid.
    months = annuity_term(D(500000), D("7.8"), D(23000))
    loan = Loan(D(500000), D("7.8"), months, payment=D(23000))
    assert months == 24
    assert loan.schedule[-1].payment < 23000
    assert loan.total_interest < 52000


@pytest.mark.parametrize("kind", ["annuity", "diff"])
@pytest.mark.parametrize("extra", [D(0), D("333.33"), D(10**9)])
@pytest.mark.parametrize(
    ("principal", "rate", "months"),
    [(D("0.01"), D(5), 12), (D(320000), D("6.5"), 360), (D(1000), D(0), 7), (D(99999), D(3), 1)],
)
def test_schedule_always_adds_up(principal, rate, months, kind, extra):
    loan = Loan(principal, rate, months, kind, extra=extra)
    rows = loan.schedule
    assert rows[-1].balance == 0
    assert len(rows) <= months
    assert sum(row.principal + row.extra for row in rows) == principal
    assert sum(row.payment for row in rows) == loan.total_paid
    for row in rows:
        assert row.payment == row.principal + row.interest + row.extra
        assert min(row.payment, row.principal, row.interest, row.extra, row.balance) >= 0


def test_differentiated_payments_fall():
    # Same loan as the original test.bat, which rounded these up to whole units.
    payments = [row.payment for row in Loan(D(500000), D("7.8"), 8, "diff").schedule]
    assert payments[0] == D("65750.00")
    assert payments[-1] == D("62906.25")
    assert payments == sorted(payments, reverse=True)


def test_extra_payments_shorten_the_loan():
    regular = Loan(D(320000), D("6.5"), 360)
    faster = Loan(D(320000), D("6.5"), 360, extra=D(300))
    assert len(faster.schedule) < len(regular.schedule) == 360
    assert faster.total_interest < regular.total_interest


@pytest.mark.parametrize(
    "arguments",
    [(D(0), D(5), 12), (D(100), D(-1), 12), (D(100), D(5), 0), (D(100), D(5), 1201)],
)
def test_invalid_loans(arguments):
    with pytest.raises(LoanError):
        Loan(*arguments)

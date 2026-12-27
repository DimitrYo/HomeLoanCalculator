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


@pytest.mark.parametrize("years", [41, 50, 100])
def test_rounding_never_leaves_a_huge_last_payment(years):
    # Rounded to cents, this payment only just covers the interest.
    rows = Loan(D(100000), D(30), years * 12).schedule
    assert rows[-1].payment <= rows[0].payment * D("1.1")


@pytest.mark.parametrize("principal", [D(100), D(20000), D(400000)])
@pytest.mark.parametrize("rate", [D(0), D("3.37"), D("7.2"), D(18), D(103)])
def test_last_payment_is_close_to_the_others(principal, rate):
    for months in (1, 12, 180, 360, 600):
        rows = Loan(principal, rate, months).schedule
        assert rows[-1].payment <= rows[0].payment * D("1.1")


def test_borrowing_stays_within_the_payment():
    # The formula alone gives 99,999.99, which 2,500 a month never repays.
    principal = annuity_principal(D(2500), D(30), 1200)
    loan = Loan(principal, D(30), 1200, payment=D(2500))
    assert D(99999) < principal < D("99999.99")
    assert loan.schedule[-1].payment <= D(2750)


def test_exact_half_cents_of_interest_round_up():
    # 165,000 at 4.75% is exactly 653.125 in the first month.
    assert Loan(D(165000), D("4.75"), 360).schedule[0].interest == D("653.13")


def test_rate_change_recalculates_equal_payments():
    loan = Loan(D(320000), D(3), 240, rate_changes=((120, D(6)),))
    before, after = loan.schedule[:120], loan.schedule[120:]
    assert before == Loan(D(320000), D(3), 240).schedule[:120]
    assert after[0].payment == annuity_payment(before[-1].balance, D(6), 120)
    assert len({row.payment for row in after[:-1]}) == 1
    assert len(loan.schedule) == 240


def test_rate_change_keeps_the_principal_part_of_falling_payments():
    loan = Loan(D(240000), D(3), 240, "diff", rate_changes=((120, D(6)),))
    assert {row.principal for row in loan.schedule} == {D(1000)}
    # Half the balance at twice the rate.
    assert loan.schedule[120].interest == loan.schedule[0].interest == D(600)


@pytest.mark.parametrize("kind", ["annuity", "diff"])
@pytest.mark.parametrize("extra", [D(0), D(500), D(10**6)])
@pytest.mark.parametrize("later_rate", [D(0), D(6), D(40)])
@pytest.mark.parametrize("change", [1, 120, 239])
def test_schedule_with_a_rate_change_adds_up(kind, extra, later_rate, change):
    rows = Loan(
        D(320000), D(3), 240, kind, extra=extra, rate_changes=((change, later_rate),)
    ).schedule
    assert rows[-1].balance == 0
    assert sum(row.principal + row.extra for row in rows) == 320000
    if len(rows) > change:
        assert rows[-1].payment <= rows[change].payment * D("1.1")


def test_two_rate_changes():
    # The planned Ukrainian youth loan: 7%, 10% after 3 years, 12% after 10 years.
    rows = Loan(D(10**6), D(7), 240, rate_changes=((36, D(10)), (120, D(12)))).schedule
    assert rows[36].payment == annuity_payment(rows[35].balance, D(10), 204)
    assert rows[120].payment == annuity_payment(rows[119].balance, D(12), 120)
    assert len({row.payment for row in rows[:-1]}) == 3


def test_negligible_interest():
    assert annuity_payment(D(1200), D("1e-80"), 12) == D(100)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"principal": D(0)}, "at least 0.01"),
        ({"principal": D("100.005")}, "whole cents"),
        ({"principal": D("NaN")}, "finite"),
        ({"annual_rate": D(-1)}, "negative"),
        ({"months": 0}, "between 1 and 1200"),
        ({"months": 1201}, "between 1 and 1200"),
        ({"extra": D(-1)}, "negative"),
        ({"type": "other"}, "type must be"),
        ({"payment": D(0)}, "never repays"),
        ({"payment": D(-5)}, "never repays"),
        ({"payment": D(10)}, "never repays"),
        ({"type": "diff", "payment": D(100)}, "falling payments"),
        ({"rate_changes": ((5, D(-1)),)}, "negative"),
        ({"rate_changes": ((0, D(5)),)}, "before the loan ends"),
        ({"rate_changes": ((12, D(5)),)}, "before the loan ends"),
        ({"rate_changes": ((5, D(5)), (5, D(6)))}, "after the one before"),
    ],
)
def test_invalid_loans(changes, message):
    with pytest.raises(LoanError, match=message):
        Loan(**({"principal": D(1000), "annual_rate": D(12), "months": 12} | changes))


def test_floats_are_refused():
    with pytest.raises(TypeError, match="Decimal"):
        Loan(1000.0, D(5), 12)

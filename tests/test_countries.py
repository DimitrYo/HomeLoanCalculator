from datetime import date
from decimal import Decimal as D
from urllib.parse import urlsplit

import pytest

from home_loan_calculator import Loan, annuity_payment, countries

TODAY = date(2026, 12, 27)
EU = "AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE"
STATUSES = {"law", "regulator", "recommendation", "practice", "none", "unknown"}


def check(code, loan, today=TODAY, **options):
    result = countries.check(loan, code, today=today, **options)
    return result, {limit["id"]: limit for limit in result["limits"]}


def cash(code, price, loan, **options):
    result, _ = check(code, Loan(D(loan), D(3), 240), home_price=D(price), **options)
    return {item["id"]: item["amount"] for item in result["cash"]}


def test_all_eu_countries_and_ukraine():
    assert set(countries.CODES) == {*EU.split(), "UA"}


@pytest.mark.parametrize("code", countries.CODES)
def test_every_rule_has_texts_and_a_source(code):
    country = countries.load(code)
    rules = [rule for rule in country.values() if isinstance(rule, dict)] + country["other"]
    assert len(rules) >= 9
    for rule in rules:
        assert rule["status"] in STATUSES
        assert rule["summary"].keys() == {"en", "de", "uk"}
        assert all(10 < len(text) <= 180 for text in rule["summary"].values())
        assert urlsplit(rule["source"]).scheme == "https"
        assert rule["quote"]
        assert rule["source_name"]
        assert isinstance(rule["official"], bool)
    # Every loan can be checked, today and after all known changes.
    for today in (TODAY, date(2027, 7, 2)):
        for first_home in (False, True):
            check(
                code,
                Loan(D(300000), D(4), 360),
                today,
                home_price=D(350000),
                income=D(5000),
                first_home=first_home,
            )


def test_limits_of_austria():
    loan = Loan(D(380000), D(3), 480)
    _, limits = check("AT", loan, home_price=D(400000), income=D(4000))
    assert limits["min_down_payment"]["ok"] is False
    assert limits["min_down_payment"]["needed"] == 40000
    assert limits["max_term"]["ok"] is False
    # 380,000 at 3% for 40 years: 1,360.34 of 4,000 is 34%.
    assert limits["max_payment_share"]["ok"] is True
    assert limits["max_payment_share"]["value"] == 34
    _, limits = check("AT", loan, home_price=D(400000), income=D(4000), other_loans=D(400))
    assert limits["max_payment_share"]["ok"] is False
    assert limits["max_payment_share"]["highest_payment"] == 1200


def test_nothing_is_judged_without_the_numbers():
    _, limits = check("AT", Loan(D(100000), D(3), 240))
    assert limits["min_down_payment"]["ok"] is limits["max_payment_share"]["ok"] is None
    assert limits["purchase_tax"]["ok"] is None


@pytest.mark.parametrize(
    ("code", "price", "first_home", "tax"),
    [
        ("AT", 400000, False, 14000),
        # 12.5% above the free 200,000, but of everything above 600,000.
        ("BE", 500000, False, 37500),
        ("BE", 600000, False, 50000),
        ("BE", 600001, False, D("75000.13")),
        # 1.5% of 85,000, 2.5% of the next 85,000, 4% of the rest.
        ("CY", 300000, False, 1275 + 2125 + 5200),
        ("DK", 3000000, False, 18000 + 1850),
        # The rate applies to the whole price.
        ("ES", 250000, False, 13500),
        ("ES", 300000, False, 18000),
        ("GR", 300000, False, 9270),
        ("GR", 300000, True, 3090),
        ("IE", 1200000, False, 10000 + 4000),
        ("IT", 40000, False, 1000),
        # 7% less the credit, but at least 100.
        ("LU", 800000, False, 11000),
        ("LU", 500000, False, 100),
        ("LV", 4000000, False, 50000),
        ("MT", 300000, False, 7000 + 5000),
        ("MT", 300000, True, 5000),
        ("PL", 600000, True, 0),
        # 2% to 145,470, 5% to 198,347 and 7% of the rest, above the free 106,346.
        ("PT", 250000, False, D("782.48") + D("2643.85") + D("3615.71")),
        ("PT", 700000, False, 42000),
        ("UA", 2000000, False, 20000),
        ("UA", 2000000, True, 0),
    ],
)
def test_purchase_tax(code, price, first_home, tax):
    rule = countries.load(code)["purchase_tax"]
    assert countries.purchase_tax(rule, D(price), first_home) == tax


def test_money_needed_to_buy():
    assert cash("AT", 400000, 320000, one_off_fees=D(500)) == {
        "down_payment": 80000,
        "purchase_tax": 14000,
        "other_purchase_costs": 4400,
        "loan_tax": 4608,
        "one_off_fees": 500,
    }


def test_known_changes_start_on_their_date():
    loan = Loan(D(85000), D(3), 240)
    for today, ok in ((date(2027, 1, 31), True), (date(2027, 2, 1), False)):
        _, limits = check("BG", loan, today, home_price=D(100000))
        assert limits["min_down_payment"]["ok"] is ok


def test_first_home():
    loan = Loan(D(90000), D(3), 240)
    for first_home in (True, False):
        _, limits = check("HU", loan, home_price=D(100000), first_home=first_home)
        assert limits["min_down_payment"]["ok"] is first_home


def test_payment_is_tested_at_a_higher_rate():
    loan = Loan(D(200000), D(3), 360)
    _, limits = check("LT", loan, income=D(3000))
    assert limits["max_payment_share"]["tested_payment"] == annuity_payment(D(200000), D(6), 360)
    # Slovakia: at most 6% over 30 years, but never less than the real payment.
    _, limits = check("SK", Loan(D(200000), D(5), 120), income=D(3000))
    assert limits["max_payment_share"]["tested_payment"] == annuity_payment(D(200000), D(5), 120)
    # 60% of what is left above the subsistence minimum.
    assert limits["max_payment_share"]["highest_payment"] == D("1622.87")


def test_hungary_allows_more_from_a_higher_income():
    loan = Loan(D(20000000), D(6), 240)
    for income, limit in ((799999, 50), (800000, 60)):
        _, limits = check("HU", loan, income=D(income))
        assert limits["max_payment_share"]["limit"] == limit


def test_loan_compared_with_income():
    loan = Loan(D(240000), D(3), 240)
    assert check("IE", loan, income=D(5000))[1]["max_debt_to_income"]["ok"] is False
    assert check("IE", loan, income=D(5000), first_home=True)[1]["max_debt_to_income"]["ok"] is True


def test_own_purchase_tax_replaces_the_capital():
    loan = Loan(D(240000), D(3), 360)
    result, _ = check("DE", loan, home_price=D(300000))
    assert result["tax_place"]["en"] == "Berlin"
    assert cash("DE", 300000, 240000)["purchase_tax"] == 18000
    result, _ = check("DE", loan, home_price=D(300000), tax_percent=D("3.5"))
    assert "tax_place" not in result
    assert cash("DE", 300000, 240000, tax_percent=D("3.5"))["purchase_tax"] == 10500


@pytest.mark.parametrize(("years", "ok"), [(35, True), (36, None), (40, None), (41, False)])
def test_long_terms_in_portugal_depend_on_age(years, ok):
    _, limits = check("PT", Loan(D(100000), D(3), years * 12))
    assert limits["max_term"]["ok"] is ok


def test_income_counts_only_where_there_is_a_limit():
    kinds = {code: countries.income_kind(code) for code in ("AT", "MT", "DE")}
    assert kinds == {"AT": "net", "MT": "gross", "DE": None}


def share(code, loan, income, **options):
    _, limits = check(code, loan, income=D(income), **options)
    return limits["max_payment_share"]


@pytest.mark.parametrize(("price", "ok"), [(174999, None), (175000, False)])
def test_malta_exempts_cheap_homes(price, ok):
    loan = Loan(D(170000), D(3), 360)
    _, limits = check("MT", loan, home_price=D(price), income=D(1500))
    assert limits["min_down_payment"]["ok"] is ok
    assert limits["max_payment_share"]["ok"] is ok
    assert ("limit" in limits["min_down_payment"]) is (ok is not None)


def test_a_later_rate_is_not_applied_to_the_whole_loan():
    loan = Loan(D(1000000), D(3), 240, rate_changes=((120, D(8)),))
    result = share("PL", loan, 18000)
    assert result["ok"] is True
    assert result["tested_payment"] == loan.schedule[120].payment


def test_a_fixed_rate_needs_no_test():
    loan = Loan(D(200000), D(3), 360)
    result = share("EE", loan, 2000)
    assert (result["ok"], result["ok_if_fixed"]) == (None, True)
    # The payment itself is too high.
    assert share("EE", loan, 1600)["ok"] is False
    # The rate is not fixed.
    changing = Loan(D(200000), D(3), 360, rate_changes=((60, D("3.1")),))
    assert share("LT", changing, 2000)["ok"] is False


def test_italian_limit_is_exactly_a_third():
    result = share("IT", Loan(D(120000), D(0), 120), 3000)
    assert (result["ok"], result["highest_payment"], result["limit"]) == (True, 1000, D("33.3"))


@pytest.mark.parametrize(
    ("code", "price", "years", "name", "amount"),
    [
        ("LT", 1000000, 20, "other_purchase_costs", 4500),
        ("LT", 2000000, 20, "other_purchase_costs", 6050),
        ("PT", 200000, 5, "loan_tax", 600),
        ("PT", 200000, 4, "loan_tax", 500),
        ("SI", 299999, 20, "other_purchase_costs", 80),
        ("SI", 300000, 20, "other_purchase_costs", None),
    ],
)
def test_charges_have_limits(code, price, years, name, amount):
    result, _ = check(code, Loan(D(100000), D(3), years * 12), home_price=D(price))
    assert {item["id"]: item["amount"] for item in result["cash"]}.get(name) == amount

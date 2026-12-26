from decimal import Decimal

import pytest

from home_loan_calculator.parsing import parse_amount, parse_decimal


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("400000", "400000"),
        ("400.000", "400000"),
        ("400,000", "400000"),
        ("400 000", "400000"),
        ("400\u00a0000", "400000"),
        ("400\u202f000,50", "400000.50"),
        ("400'000", "400000"),
        ("1.234.567", "1234567"),
        ("1.234,56", "1234.56"),
        ("1,234.56", "1234.56"),
        ("1234.56", "1234.56"),
        ("1234,5", "1234.5"),
        ("1263.60", "1263.60"),
        ("0.500", "0.5"),
        (".5", "0.5"),
        ("€400 000", "400000"),
        ("400 000 ₴", "400000"),
        ("$1,234.56", "1234.56"),
        (" 0 ", "0"),
    ],
)
def test_amounts(text, expected):
    assert parse_amount(text) == Decimal(expected)


@pytest.mark.parametrize(
    "text",
    [
        *("", " ", "€", ".", "400,", "400 00", "400k", "1e5", "nan", "0x10", "1_000", "12 %"),
        *(
            "4€00",
            "€€5",
            "$5€",
            "4000.000",
            "1.234.56",
            "1,234,56",
            "1.234,567,8",
            "1.234,567",
            "1 234.567",
        ),
        *("-5", "\u22125", "$-5"),
    ],
)
def test_unclear_amounts_are_errors(text):
    with pytest.raises(ValueError):
        parse_amount(text)


@pytest.mark.parametrize(
    ("text", "expected"),
    [("6.5", "6.5"), ("6,5", "6.5"), ("6.500", "6.5"), ("7.2%", "7.2"), ("7 %", "7"), ("0", "0")],
)
def test_rates(text, expected):
    assert parse_decimal(text) == Decimal(expected)


@pytest.mark.parametrize("text", ["", "%", "6 5", "6.5.1", "1,234.5", "-1", "inf", "6.", "6%%"])
def test_unclear_rates_are_errors(text):
    with pytest.raises(ValueError):
        parse_decimal(text)

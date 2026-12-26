import csv
import io
import json

import pytest

from home_loan_calculator.cli import main


def run_json(capsys, command):
    assert main([*command.split(), "--format", "json"]) == 0
    return json.loads(capsys.readouterr().out)


@pytest.mark.parametrize(
    ("command", "field", "expected"),
    [
        # Valid commands from the original test.bat.
        (
            "--type=annuity --principal=1000000 --periods=60 --interest=10",
            "first_payment",
            21247.04,
        ),
        ("--type=annuity --payment=8722 --periods=120 --interest=5.6", "principal", 800018.69),
        ("--type=annuity --principal=500000 --payment=23000 --interest=7.8", "term_months", 24),
        ("--type=diff --principal=500000 --periods=8 --interest=7.8", "first_payment", 65750),
        ("--type=diff --principal=1000000 --periods=10 --interest=103", "first_payment", 185833.33),
        # --type may now be left out.
        ("--principal=1000000 --periods=60 --interest=10", "first_payment", 21247.04),
        ("--principal=1000 --years=1.5 --interest=5", "term_months", 18),
        ("--home-price=400000 --down-payment=20% --years=30 --interest=5", "principal", 320000),
        ("--home-price=400000 --down-payment=50000 --years=30 --interest=5", "principal", 350000),
    ],
)
def test_calculations(capsys, command, field, expected):
    assert run_json(capsys, command)[field] == expected


@pytest.mark.parametrize(
    ("command", "message"),
    [
        # Invalid commands from the original test.bat.
        ("--type=diff --principal=1000000 --interest=10 --payment=100000", "--type diff"),
        ("--type=annuity --principal=100000 --payment=10400 --periods=8", "--interest"),
        ("--type=diff --principal=30000 --periods=-14 --interest=10", "between 1 and 1200"),
        ("--principal=1000 --interest=5", "exactly two"),
        ("--principal=1000 --interest=5 --periods=12 --payment=90", "exactly two"),
        ("--principal=1000 --interest=10 --payment=5", "never repays"),
        ("--principal=1000 --interest=nan --periods=12", "not a number"),
        ("--principal=1,000 --interest=5 --periods=12", "not a number"),
        ("--principal=0 --interest=5 --periods=12", "at least 0.01"),
        ("--principal=1e999999 --interest=5 --periods=12", "too large"),
        ("--principal=1000 --interest=5 --years=0.3", "whole number of months"),
        ("--principal=1000 --home-price=2000 --interest=5 --years=1", "not allowed with"),
        ("--principal=1000 --down-payment=5% --interest=5 --years=1", "needs --home-price"),
        ("--principal=1000 --mortgage-insurance=1 --interest=5 --years=1", "needs --home-price"),
        ("--home-price=1000 --down-payment=100% --interest=5 --years=1", "smaller than"),
    ],
)
def test_bad_input_is_explained(capsys, command, message):
    with pytest.raises(SystemExit) as exit_info:
        main(command.split())
    assert exit_info.value.code == 2
    assert message in capsys.readouterr().err


def test_home_costs(capsys):
    result = run_json(
        capsys,
        "--home-price 400000 --down-payment 10% --interest 6.5 --years 30 "
        "--property-tax 4800 --insurance 1800 --mortgage-insurance 0.5",
    )
    assert result["monthly_mortgage_insurance"] == 150
    assert 0 < result["mortgage_insurance_months"] < 360
    assert result["first_month_total"] == pytest.approx(result["first_payment"] + 400 + 150 + 150)


def test_no_mortgage_insurance_at_80_percent(capsys):
    result = run_json(
        capsys,
        "--home-price 400000 --down-payment 20% --interest 6.5 --years 30 --mortgage-insurance 1",
    )
    assert result["monthly_mortgage_insurance"] == 0


def test_csv_schedule(capsys):
    main(["--principal", "1000", "--interest", "5", "--periods", "12", "--format", "csv"])
    rows = list(csv.DictReader(io.StringIO(capsys.readouterr().out)))
    assert len(rows) == 12
    assert float(rows[-1]["balance"]) == 0


def test_text_output(capsys):
    main(["--principal", "1000", "--interest", "5", "--years", "1", "--extra", "10", "--schedule"])
    out = capsys.readouterr().out
    assert "Monthly payment" in out
    assert "Interest saved" in out
    assert "balance" in out

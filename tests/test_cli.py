import csv
import io
import json
import shlex
import sys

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
        # Numbers as people write them.
        (
            "--home-price=400.000 --down-payment=80,000 --years=30 --interest=6,5",
            "principal",
            320000,
        ),
        ("--principal=200000 --years=22.67 --interest=3.37%", "term_months", 272),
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
        ("--type=diff --principal=1000000 --interest=10 --payment=100000", "falling payments"),
        ("--type=annuity --principal=100000 --payment=10400 --periods=8", "--interest"),
        ("--type=diff --principal=30000 --periods=-14 --interest=10", "between 1 and 1200"),
        ("--principal=1000 --interest=5", "exactly two"),
        ("--principal=1000 --interest=5 --periods=12 --payment=90", "exactly two"),
        ("--principal=1000 --interest=10 --payment=5", "never repays"),
        ("--principal=1000 --interest=nan --periods=12", "not a number"),
        ("--principal=400000 --interest='6 5' --periods=12", "not a number"),
        ("--principal=1,00,0 --interest=5 --periods=12", "not an amount"),
        ("--principal=0 --interest=5 --periods=12", "at least 0.01"),
        ("--principal=1000000000000 --interest=5 --periods=12", "too large"),
        ("--principal=1000 --interest=5 --years=0.3", "whole months"),
        ("--principal=1000 --home-price=2000 --interest=5 --years=1", "not allowed with"),
        ("--principal=1000 --down-payment=5% --interest=5 --years=1", "needs a home price"),
        ("--principal=1000 --mortgage-insurance=1 --interest=5 --years=1", "needs a home price"),
        (
            "--principal=1000 --payment=50 --interest=5 --later-rate=6 --rate-change-after=1",
            "needs the term",
        ),
        (
            "--principal=1000 --interest=5 --years=9 --later-rate=6",
            "when the interest rate changes",
        ),
        ("--principal=1000 --interest=5 --years=9 --rate-change-after=6", "new interest rate"),
        (
            "--principal=1000 --interest=5 --years=9 --rate-change-after-2=6 --later-rate-2=5",
            "first change before",
        ),
        ("--principal=1000 --interest=5 --years=9 --country=XX", "invalid choice"),
        ("--principal=1000 --interest=5 --years=1 --fee-percent=100", "less than 100%"),
        ("--home-price=1000 --down-payment=100% --interest=5 --years=1", "smaller than"),
    ],
)
def test_bad_input_is_explained(capsys, command, message):
    with pytest.raises(SystemExit) as exit_info:
        main(shlex.split(command))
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


def test_published_cfpb_sample_loan(capsys):
    """Sample Loan Estimate, files.consumerfinance.gov/f/201207_cfpb_loan-estimate.pdf"""
    result = run_json(
        capsys,
        "--home-price 180000 --down-payment 18000 --interest 3.875 --years 30 "
        "--property-tax 1263.60 --insurance 1209.96 --mortgage-insurance 0.6074 --schedule",
    )
    assert result["first_payment"] == 761.78
    assert result["monthly_property_tax"] == 105.30
    assert result["monthly_insurance"] == 100.83
    assert result["monthly_mortgage_insurance"] == 82
    assert round(result["first_month_total"]) == 1050
    assert round(sum(row["principal"] for row in result["schedule"][:60])) == 15773


def test_rate_change(capsys):
    command = "--principal 320000 --interest 3 --years 20 --rate-change-after 10 --later-rate 6"
    result = run_json(capsys, command)
    # 320,000 at 3% for 20 years, then what is left at 6% for 10 years.
    assert result["first_payment"] == 1774.71
    assert result["rate_changes"] == [
        {"after_months": 120, "interest_percent": 6, "payment": 2040.47}
    ]


def test_loan_repaid_before_the_rate_changes(capsys):
    command = "--principal 1000 --interest 3 --years 20 --extra 500 --rate-change-after 10"
    assert run_json(capsys, f"{command} --later-rate 6")["rate_changes"][0]["payment"] is None
    main([*command.split(), "--later-rate", "6"])
    assert "after change" not in capsys.readouterr().out


def test_fees(capsys):
    # 23 months: two yearly fees.
    result = run_json(
        capsys,
        "--principal 23000 --interest 0 --periods 23 "
        "--fee 500 --fee-percent 1,5 --fee-monthly 5 --fee-yearly 60",
    )
    assert result["percent_fee"] == 345
    assert result["one_off_fees"] == 845
    assert result["regular_fees"] == 23 * 5 + 2 * 60
    assert result["total_cost"] == 23000 + 845 + 235
    assert result["first_month_total"] == 1000 + 5 + 5


def test_paying_early_stops_regular_fees(capsys):
    command = "--principal 24000 --interest 0 --periods 24 --extra 1000 --fee-monthly 5"
    assert run_json(capsys, f"{command} --fee-yearly 60")["total_fees"] == 12 * 5 + 60


def test_no_fees_leave_the_output_alone(capsys):
    result = run_json(capsys, "--principal 1000 --interest 5 --years 1 --fee 0 --fee-monthly 0")
    assert not [name for name in result if "fee" in name or name == "total_cost"]


def test_early_payoff_is_reported(capsys):
    result = run_json(capsys, "--principal 100 --interest 5 --years 30")
    assert result["repaid_in_months"] < result["term_months"] == 360
    main(["--principal", "100", "--interest", "5", "--years", "30"])
    assert "Repaid in" in capsys.readouterr().out


def test_rules_need_a_country(capsys):
    with pytest.raises(SystemExit):
        main(["--principal", "100000", "--interest", "3", "--years", "20", "--income", "3000"])
    assert "need --country" in capsys.readouterr().err


def test_old_encoding_does_not_stop_the_rules(monkeypatch):
    output = io.TextIOWrapper(io.BytesIO(), encoding="cp1251")
    monkeypatch.setattr(sys, "stdout", output)
    assert (
        main(["--principal", "100000", "--interest", "3", "--years", "20", "--country", "SE"]) == 0
    )

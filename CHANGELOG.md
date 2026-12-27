# Changelog

## 3.0.0 (2026-12-27)

- New: rules of the 27 EU countries and Ukraine, each with its source. The calculator checks the down
  payment, term and payment, and adds up the money needed to buy. On the page, or with `--country`,
  `--income`, `--other-loans`, `--first-home` and `--purchase-tax`.
- New: all groups of the Ukrainian programme єОселя.
- New: the page and the README in German and Ukrainian.
- New: a second rate change.
- **Changed:** in JSON, `rate_changes` is now a list. It replaces `rate_change_after_months`,
  `later_interest_percent` and `payment_after_rate_change`. In Python, `Loan` has `rate_changes`
  instead of `rate_change_after` and `later_rate`.

## 2.3.0 (2026-12-27)

- New: one-off, monthly and yearly fees, on the page and with `--fee`, `--fee-percent`,
  `--fee-monthly` and `--fee-yearly`. The comparison says which offer costs least with fees.

## 2.2.0 (2026-12-27)

- New: a rate that changes once during the loan, on the page and with `--rate-change-after` and
  `--later-rate`.
- New: keep offers on the page and compare them side by side.
- New example: a єОселя loan from Ukraine.
- A reload no longer opens "Taxes and insurance" when it is empty.

## 2.1.0 (2026-12-26)

- New: `homeloan-web`, a page that runs on your own computer.
- Numbers are read the way people write them: `400,000`, `400.000`, `400 000`, `6,5` and `6.5%`.
  **`400.000` now means 400,000 (it was 400), and `1.234` means 1,234.** Unclear numbers such as
  `400 00` are refused.
- Fixed: long loans at high rates could end in a huge last payment, and interest of exactly half a
  cent could be rounded down.
- "Total paid" is now "Total paid on the loan". Scripts should read `--format json`.
- Python: `Loan` rejects floats, parts of a cent and impossible payments.

## 2.0.0 (2026-12-26)

The project was renamed from LoanCalculator, and `creditcalc.py` became the command `homeloan`.

- `--type`, `--principal`, `--periods`, `--interest` and `--payment` keep their names. `--type` is
  now optional.
- Amounts are exact to the cent. The old script rounded payments up and overstated the overpayment,
  which is now called "Total interest".
- Errors exit with code 2 instead of 0. Giving loan amount, term and payment together is an error.

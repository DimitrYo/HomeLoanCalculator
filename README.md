# HomeLoanCalculator

A calculator for mortgages and other fixed-rate loans, for the command line and the browser. It works out the monthly
payment, the loan you can afford or the time to repay, and prints the full payment schedule.

- Annuity loans (equal payments) and differentiated loans (equal principal parts, falling payments)
- Home price and down payment, property tax, home insurance and mortgage insurance (PMI)
- Extra monthly payments, with the time and interest they save
- A local web page with a balance chart, plus text, JSON and CSV output
- Amounts rounded to cents every month, with a last payment that clears the loan exactly
- Any currency, no dependencies, and everything runs on your own computer

## Install

You need Python 3.11 or newer. With [uv](https://docs.astral.sh/uv/):

```sh
uv tool install git+https://github.com/DimitrYo/HomeLoanCalculator
```

or with pip:

```sh
pip install git+https://github.com/DimitrYo/HomeLoanCalculator
```

Then run `homeloan-web` for the web page or `homeloan --help` for the command line.
`python -m home_loan_calculator` works like `homeloan`.

## Web page

```sh
homeloan-web
```

This opens the calculator in your browser and updates the results as you type. It accepts
connections from your own computer only and stops when you press Ctrl+C.

![The web page: loan details on the left, the monthly payment, balance chart and payment schedule on the right](docs/web.png)

The address bar holds your numbers, so you can reload or save them as a bookmark. The port changes
on every start; use `homeloan-web --port 8123` to keep bookmarks working. `--no-browser` only
prints the address.

## Command-line examples

The rates and costs below are only illustrations. Use the ones from your own offer.

### What will this home cost per month?

```console
$ homeloan --home-price 400000 --down-payment 10% --interest 6.5 --years 30 --property-tax 4800 --insurance 1800 --mortgage-insurance 0.5
Home price                           400,000.00
Down payment                          40,000.00
Loan amount                          360,000.00
Interest rate                              6.5%
Term                                   30 years
Monthly payment                        2,275.44
Last payment                           2,281.04
Total interest                       459,164.00
Total paid                           819,164.00
Property tax / month                     400.00
Insurance / month                        150.00
Mortgage insurance / month               150.00
Mortgage insurance ends after 7 years 11 months
Total for first month                  2,975.44
```

### How much does paying extra save?

```console
$ homeloan --principal 320000 --interest 6.5 --years 30 --extra 300
Loan amount                          320,000.00
Interest rate                              6.5%
Term                                   30 years
Monthly payment with extra             2,322.62
Last payment                           2,072.87
Total interest                       269,695.73
Total paid                           589,695.73
Extra per month                          300.00
Repaid in                     21 years 2 months
Time saved                    8 years 10 months
Interest saved                       138,444.91
```

### How much can I borrow?

Leave out the loan amount and give the payment you can afford:

```console
$ homeloan --payment 2000 --interest 6.5 --years 30
Loan amount                   316,421.63
Interest rate                       6.5%
Term                            30 years
Monthly payment                 2,000.00
Last payment                    2,000.25
Total interest                403,578.62
Total paid                    720,000.25
```

### How long will it take?

Leave out the term:

```console
$ homeloan --principal 320000 --interest 6.5 --payment 2500
Loan amount                          320,000.00
Interest rate                              6.5%
Term                          18 years 3 months
Monthly payment                        2,500.00
Last payment                           2,012.79
Total interest                       227,012.79
Total paid                           547,012.79
```

### Differentiated payments and the schedule

```console
$ homeloan --type diff --principal 500000 --interest 7.8 --periods 8 --schedule
Loan amount                   500,000.00
Interest rate                       7.8%
Term                            8 months
First payment                  65,750.00
Last payment                   62,906.25
Total interest                 14,625.00
Total paid                    514,625.00

month         payment       principal        interest           extra         balance
    1       65,750.00       62,500.00        3,250.00            0.00      437,500.00
    2       65,343.75       62,500.00        2,843.75            0.00      375,000.00
    3       64,937.50       62,500.00        2,437.50            0.00      312,500.00
    4       64,531.25       62,500.00        2,031.25            0.00      250,000.00
    5       64,125.00       62,500.00        1,625.00            0.00      187,500.00
    6       63,718.75       62,500.00        1,218.75            0.00      125,000.00
    7       63,312.50       62,500.00          812.50            0.00       62,500.00
    8       62,906.25       62,500.00          406.25            0.00            0.00
```

### Use the numbers elsewhere

```sh
homeloan --principal 320000 --interest 6.5 --years 30 --format csv > schedule.csv
homeloan --principal 320000 --interest 6.5 --years 30 --format json --schedule
```

In both formats, `payment`, `first_payment` and `last_payment` include any `--extra`.

## Command-line options

For an annuity loan, give `--interest` and exactly two of loan amount, term and payment. For a
differentiated loan, give the interest, loan amount and term.

| Option | Meaning |
| --- | --- |
| `--interest PERCENT` | Nominal yearly rate, such as `6.5`. Required; may be `0`. |
| `--type annuity\|diff` | Payment type. Default: `annuity`. |
| `--principal AMOUNT` | Loan amount. |
| `--home-price AMOUNT` | Price of the home, instead of `--principal`. |
| `--down-payment AMOUNT\|PERCENT%` | Subtracted from the home price: `80000` or `20%`. |
| `--periods MONTHS` / `--years YEARS` | Term, up to 100 years. |
| `--payment AMOUNT` | Monthly payment. Annuity only. |
| `--extra AMOUNT` | Extra paid towards the principal every month. |
| `--property-tax AMOUNT` | Property tax per year. |
| `--insurance AMOUNT` | Home insurance per year. |
| `--mortgage-insurance PERCENT` | Yearly premium as a percentage of the original loan. Needs `--home-price`. |
| `--schedule` | Also print every payment (text and JSON). |
| `--format text\|json\|csv` | Output format. `csv` is always the schedule. |

Write amounts as `1234.56`, without thousands separators. Invalid input prints an explanation and
exits with code 2.

## How it works

With loan amount $P$, monthly rate $i$ (yearly rate ÷ 12 ÷ 100) and $n$ months:

- Annuity payment: $A = P \cdot \dfrac{i(1+i)^n}{(1+i)^n - 1}$, or $P / n$ at 0% interest
- Differentiated payment in month $m$: $D_m = \dfrac{P}{n} + i \left(P - \dfrac{P(m-1)}{n}\right)$

Payments and monthly interest are rounded to the nearest cent, and the last payment absorbs the
difference. That is why it can differ slightly from the others.

Limits to keep in mind:

- The rate is fixed for the whole term, and interest is charged monthly. Lenders that count days
  or round differently will show slightly different numbers.
- Property tax and insurance stay constant. They are not part of "Total paid", which covers the
  loan only.
- Mortgage insurance is charged while the balance is above 80% of the original home price. Your
  lender's rules may differ.
- Fees, closing costs, prepayment penalties and tax deductions are not included.

This is an estimate, not financial advice.

## Use from Python

```python
from decimal import Decimal

from home_loan_calculator import Loan

loan = Loan(Decimal(320000), Decimal("6.5"), months=360, extra=Decimal(300))
print(loan.total_interest, len(loan.schedule))
```

## Upgrading from version 1

Version 1 was the single script `creditcalc.py` in the repository then called LoanCalculator.

- Run `homeloan` instead of `python creditcalc.py`. The options `--type`, `--principal`,
  `--periods`, `--interest` and `--payment` keep their names, and `--type` is now optional.
- Amounts are exact to the cent. Version 1 rounded payments up to whole units and counted the last
  payment in full, so it overstated the overpayment ("Total interest" now).
- The output text is different. Scripts should read `--format json`.
- Errors exit with code 2 instead of 0. Giving loan amount, term and payment together is an error;
  version 1 ignored the payment.

## Development

```sh
uv sync                     # create the environment
sh .githooks/pre-push       # lint, check formatting and test on the oldest and newest Python
```

To run those checks automatically before each push:

```sh
git config core.hooksPath .githooks
```

There is no hosted CI. On Windows, run the script from Git Bash.

## License

[MIT](LICENSE)

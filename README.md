# HomeLoanCalculator

**English** · [Deutsch](README.de.md) · [Українська](README.uk.md)

An easy home loan calculator that runs on your own computer. Choose one of the 27 EU countries or
Ukraine, and it checks your loan against the rules there and adds up the money you need to buy.

![The calculator page in a browser: country and language, loan details, the monthly payment, the money needed to buy and the rules of the country](docs/web.png)

## Start in three steps

You do not need Python or Git.

**Windows**

1. Open **PowerShell** from the Start menu.
2. Paste this line and press Enter. It installs [uv](https://docs.astral.sh/uv/), the free tool that
   runs the calculator. When it finishes, open a new PowerShell window.

   ```sh
   winget install --id=astral-sh.uv -e
   ```

3. Start the calculator:

   ```sh
   uvx --from https://github.com/DimitrYo/HomeLoanCalculator/archive/refs/heads/main.zip homeloan-web
   ```

**macOS and Linux**

1. Open **Terminal**.
2. Install uv, then open a new Terminal window:

   ```sh
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

3. Start the calculator with the same `uvx` line as above.

Your browser opens the calculator, usually at <http://127.0.0.1:4663/>. The first start takes
longer, because uv downloads what it needs.

Keep the PowerShell or Terminal window open while you use the page. To stop, press Ctrl+C there. To
start again, run the same line again. The Up arrow key brings it back.

## Using the page

Choose your country and language at the top. Choose a question, then fill in the fields. The answer changes as you type.

- **Monthly payment.** What a home costs each month.
- **How much can I borrow?** The loan that fits a payment you can afford.
- **How long will it take?** When the loan is paid off at the payment you choose.

You can also:

- **Check the rules.** Enter your income to compare the payment with the limits of your country.
- **Use єОселя.** Choose Ukraine, then your group. The page fills in the terms of the state programme.
- **Pay extra.** Enter an extra monthly payment to see the interest and time it saves.
- **Add taxes and insurance.** Enter yearly amounts to see the total for the first month.
- **Compare offers.** Press **Keep this offer to compare**, then enter the next one. A table shows them
  side by side until you close the tab, and says which costs least.
- **Add fees.** Enter one-off fees (an amount, a percentage of the loan, or both) and fees per month or
  year. A low rate with high fees can still be the worse offer.
- **Change the rate later.** For a loan that is fixed for only some years, enter when the rate changes
  and the new rate, up to two times. The page shows every payment.
- **Keep the schedule.** Download every payment as a CSV file for Excel, or print the page.
- **Save your numbers.** Bookmark the page. The bookmark works while the calculator is running.

Write amounts the way you are used to: `400000`, `400,000`, `400.000` and `400 000` are the same.
So are the rates `6.5` and `6,5`.

**Your numbers are not sent anywhere.** Only your own computer can open the page. Your browser keeps
the numbers in the page address, so they can appear in its history, bookmarks and synced tabs.

## Rules of 28 countries

When you choose a country, the page shows:

- **The limits.** The smallest down payment, the longest term, and how much of your income the payments
  may take. Each one says whether it is a law, a rule of the supervisor, a recommendation or only usual.
- **The money you need to buy.** Down payment, tax on buying, and charges on the loan. Some costs have no
  fixed rate, such as a notary's scale of fees. The page names them but cannot add them up.
- **Other rules.** What repaying early may cost, compulsory insurance and state help.

Every rule links to its source. We checked them on 27 December 2026. Changes already decided start on
their date, such as the lower limits in Bulgaria from 1 February 2027.

Please keep in mind:

- This is information, not legal advice. Laws change, and a bank may ask for more than the rules do.
- It assumes that you live in the country and buy an existing home to live in. Where rules differ by
  region, it uses the capital: Berlin, Brussels, Madrid, Paris, Sofia. You can enter your own tax rate.
- Rules that depend on your age or the size of your family are described but not calculated, except the
  age limit of єОселя.
- Some sources could not be opened automatically, so a few rules come from other sites. The page says
  "not an official source" there. For Ukraine we read the rules of the operator Ukrfinzhytlo, not
  decree No. 856 itself.

Found a mistake? The rules are in
[`src/home_loan_calculator/countries`](src/home_loan_calculator/countries), one file per country, each
with the sentence it is based on.

### єОселя

All nine groups are there: military, medics, teachers, scientists and veterans (3%, then 6%), displaced
people, their parents or children and other citizens (7%, then 10%), and the "youth model" from
20 January 2027 (7%, 10%, then 12%). Up to age 25 the down payment is 10% instead of 20%. The page also
lists the help from regions and cities.

## Real examples

The page has links to the same loans. To run the commands below, first
[install `homeloan`](#command-line).

### Check us against an official form

The US consumer finance regulator (CFPB) publishes a
[sample Loan Estimate](https://files.consumerfinance.gov/f/201207_cfpb_loan-estimate.pdf), dated
July 2012. All inputs come from it. We only turned its monthly tax and insurance into yearly amounts,
and its mortgage insurance of 82 a month into 0.6074% of the loan per year.

```sh
homeloan --home-price 180000 --down-payment 18000 --interest 3.875 --years 30 --property-tax 1263.60 --insurance 1209.96 --mortgage-insurance 0.6074
```

```text
Home price                          180,000.00
Down payment                         18,000.00
Loan amount                         162,000.00
Interest rate                           3.875%
Term                                  30 years
Monthly payment                         761.78
Last payment                            764.68
Total interest                      112,243.70
Total paid on the loan              274,243.70
Property tax / month                    105.30
Insurance / month                       100.83
Mortgage insurance / month               82.00
Mortgage insurance ends after 5 years 8 months
Total for first month                 1,049.91
```

The form shows the same 761.78 for principal and interest, and a rounded total of 1,050. It charges
mortgage insurance through year 7. We stop when the loan falls to 80% of the price.

### The median US home, November 2026

The [National Association of Realtors](https://www.nar.realtor/newsroom/existing-home-sales-decreased-6-2-percent-in-november)
reports a median price of 409,400 dollars for existing homes and an average 30-year rate of 7.20%. The
20% down payment, the 30-year term and the extra 200 a month are our assumptions.

```sh
homeloan --home-price 409400 --down-payment 20% --interest 7.2 --years 30 --extra 200
```

```text
Home price                           409,400.00
Down payment                          81,880.00
Loan amount                          327,520.00
Interest rate                              7.2%
Term                                   30 years
Monthly payment with extra             2,423.17
Last payment                           1,151.37
Total interest                       347,272.63
Total paid on the loan               674,792.63
Extra per month                          200.00
Repaid in                     23 years 3 months
Time saved                     6 years 9 months
Interest saved                       125,544.75
```

Without the extra 200, the payment is 2,223.17 and the loan takes the full 30 years.

### An average loan in France, October 2026

The [Banque de France](https://www.banque-france.fr/fr/publications-et-statistiques/statistiques/panorama-des-prets-lhabitat-des-menages-octobre-2026)
reports an average rate of 3.37%, an average term of 22 years 8 months (272 months) and an average
loan a little under 200,000 euros. We assume exactly 200,000 and equal payments.

```sh
homeloan --principal 200000 --interest 3.37 --periods 272
```

```text
Loan amount                          200,000.00
Interest rate                             3.37%
Term                          22 years 8 months
Monthly payment                        1,052.52
Last payment                           1,053.00
Total interest                        86,285.92
Total paid on the loan               286,285.92
```

### A loan with a rate change: єОселя in Ukraine

The state programme [єОселя](https://eoselia.diia.gov.ua/) lends for up to 20 years at 3% for the first
10 years and 6% after that (for other groups 7%, then 10%). Its site has an example: a doctor buys a
flat for 2,294,775 hryvnias with 20% down at 3%. The 20-year term is our assumption.

```sh
homeloan --home-price 2294775 --down-payment 20% --interest 3 --years 20 --type diff --rate-change-after 10 --later-rate 6 --fee 47948 --fee-percent 1
```

```text
Home price                    2,294,775.00
Down payment                    458,955.00
Loan amount                   1,835,820.00
Interest rate                           3%
Term                              20 years
First payment                    12,238.80
Rate changes after                10 years
New interest rate                       6%
First payment after change       12,238.80
Last payment                      7,687.50
Total interest                  691,874.77
Total paid on the loan        2,527,694.77
One-off fees                     66,306.20
Total cost with fees          2,594,000.97
```

The one-off costs come from the same example: a bank fee of 1% of the loan, and 47,948 for the pension
levy, the valuation and the notary.

The site shows a monthly payment of 12,176. That matches the first of falling payments (`--type diff`)
with interest for 30 of 365 days. We count a month as one twelfth of a year, which gives 63 more. The
site does not say which payment type it uses, so ask the bank.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| `uvx` is not recognized or not found | Open a new PowerShell or Terminal window and try again. |
| `winget` is not recognized | Use another way to [install uv](https://docs.astral.sh/uv/getting-started/installation/). |
| No browser opens | Copy the address from the PowerShell or Terminal window into your browser. |
| The page says the calculator is not running | Start it again the way you did before, then reload the page. |
| "Port 4663 is in use" | Use the new address printed below that message. |
| The start fails without internet | Type `uvx --offline` instead of `uvx`. This works after the first start. |
| An amount is not accepted | Use digits only, such as `400000`. `400k` does not work. |
| Excel puts the CSV in one column | Import it with **Data > From Text/CSV** and choose the comma as delimiter. |

You normally get the newest version at each start. To force it, type `uvx --refresh` instead of `uvx`.

## What the numbers include

The result is an estimate, not financial advice.

- Interest is charged monthly. Lenders that count days or round differently show slightly different
  numbers.
- The rate stays the same unless you enter a change. After it, equal payments are worked out again
  from what you still owe and the months left. For a rate that nobody knows yet, try a few.
- Payments are in whole cents, so the last one can differ a little.
- Property tax and insurance stay the same every year. They count in the monthly total, but not in
  "Total paid on the loan".
- Mortgage insurance is charged while you owe more than 80% of the original price. Your lender's
  rules may differ.
- Fees count only if you enter them. One-off fees are paid at the start and not added to the loan. A
  yearly fee is paid for every year the loan has started. The monthly total includes a twelfth of it.
- "Costs least overall" compares interest plus fees. It does not count mortgage insurance, or that
  money paid today is worth more than money paid in 20 years.
- Not included: closing costs, penalties for early repayment and tax deductions.

## Command line

Install the commands `homeloan` and `homeloan-web` permanently:

```sh
uv tool install https://github.com/DimitrYo/HomeLoanCalculator/archive/refs/heads/main.zip
```

If they are not found afterwards, run `uv tool update-shell` and open a new window. To update them, run
`uv tool upgrade home-loan-calculator`. The
[changelog](CHANGELOG.md) lists what changed.

Give the interest rate and any two of loan amount, term and payment. `homeloan` works out the third:

```sh
homeloan --home-price 400000 --down-payment 20% --interest 6.5 --years 30
homeloan --payment 2000 --interest 6.5 --years 30
homeloan --principal 320000 --interest 6.5 --payment 2500
```

<details>
<summary>All options</summary>

| Option | Meaning |
| --- | --- |
| `--interest PERCENT` | Yearly rate, such as `6.5`. Required; may be `0`. |
| `--principal AMOUNT` | Loan amount. |
| `--home-price AMOUNT` | Price of the home, instead of `--principal`. |
| `--down-payment AMOUNT\|PERCENT%` | Subtracted from the home price: `80000` or `20%`. |
| `--years YEARS` / `--periods MONTHS` | Term, up to 100 years. |
| `--payment AMOUNT` | Monthly payment, before any extra. |
| `--extra AMOUNT` | Extra paid towards the loan every month. |
| `--rate-change-after YEARS`, `--later-rate PERCENT` | A rate change during the loan. Needs the term. `--payment` is then the payment before the change. |
| `--rate-change-after-2 YEARS`, `--later-rate-2 PERCENT` | A second change; the years count from the start. |
| `--country CODE` | Check the rules of a country, such as `AT` or `UA`. |
| `--income AMOUNT`, `--other-loans AMOUNT` | Your income and other loan payments per month, for `--country`. |
| `--first-home yes` | You have never owned a home, for `--country`. |
| `--purchase-tax PERCENT` | Tax on buying a home in your region, for `--country`. |
| `--type annuity\|diff` | Equal payments (default) or falling payments. `diff` needs the loan amount and the term. |
| `--property-tax AMOUNT`, `--insurance AMOUNT` | Property tax and home insurance per year. |
| `--mortgage-insurance PERCENT` | Yearly cost as a percentage of the original loan. Needs `--home-price`. |
| `--fee AMOUNT`, `--fee-percent PERCENT` | One-off fees: an amount, a percentage of the loan, or both. |
| `--fee-monthly AMOUNT`, `--fee-yearly AMOUNT` | Fees paid until the loan is repaid. |
| `--schedule` | Also show every payment (text and JSON). |
| `--format text\|json\|csv` | Output format. `csv` is always the schedule. |

- In an amount, a dot or comma before exactly three digits separates thousands: `1.234` is 1,234. In a
  rate or a term it is always a decimal point.
- Quote amounts with spaces: `"400 000"`. In a `.bat` file, write `20%%` instead of `20%`.
- Invalid input prints the reason and exits with code 2.
- `homeloan-web` has `--port PORT` to choose the port and `--no-browser` to only print the address.
- To get a CSV file, use the link on the page. In Windows PowerShell 5.1, `--format csv > file.csv`
  makes a file that Excel shows in one column.

</details>

<details>
<summary>JSON and Python</summary>

```sh
homeloan --principal 200000 --interest 3.37 --periods 272 --format json
```

The output starts like this:

```json
{
  "type": "annuity",
  "principal": 200000.0,
  "annual_interest_percent": 3.37,
  "term_months": 272,
  "repaid_in_months": 272,
  "first_payment": 1052.52,
  "last_payment": 1053.0,
  "total_interest": 86285.92,
```

`first_payment` and `last_payment` include any extra payment. `total_paid` covers the loan only.
`--schedule` adds every payment.

For the Python API you need Python 3.11 or newer. Run `uv add` or `pip install` with the zip address
above. Amounts must be `Decimal` values in whole cents:

```python
from decimal import Decimal

from home_loan_calculator import Loan

loan = Loan(Decimal(200000), Decimal("3.37"), months=272, extra=Decimal(100))
print(loan.schedule[0].payment, loan.total_interest, len(loan.schedule))
```

</details>

<details>
<summary>Formulas</summary>

With loan amount $P$, monthly rate $i$ (yearly rate ÷ 12 ÷ 100) and $n$ months:

- Equal payments: $A = P \cdot \dfrac{i(1+i)^n}{(1+i)^n - 1}$, or $P / n$ at 0% interest
- Falling payments, month $m$: $D_m = \dfrac{P}{n} + i \left(P - \dfrac{P(m-1)}{n}\right)$

Payments and interest are rounded to cents, and the last payment clears the rest. If that would make
the last payment more than 10% larger than the others, the regular payment is raised by a cent at a
time until it is not.

</details>

<details>
<summary>Development</summary>

```sh
uv sync                                  # create the environment
sh .githooks/pre-push                    # run the checks
git config core.hooksPath .githooks      # run them before every push
```

On Windows, run these in Git Bash. All checks run on your computer; there is no hosted CI.

</details>

## License

[MIT](LICENSE)

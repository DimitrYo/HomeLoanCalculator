"""Read numbers the way people write them.

Separators and symbols are checked by position before anything is removed, so a mistyped
number is an error instead of a different number.
"""

import re
import unicodedata
from decimal import Decimal

from .messages import UserError

_SPACES = " \u00a0\u2009\u202f"
_AMOUNT = re.compile(
    rf"""
    (?: (?P<grouped>
            [1-9]\d{{0,2}} (?P<group>[{_SPACES}'\u2019.,]) \d{{3}} (?: (?P=group)\d{{3}} )*
        )
      | (?P<plain> \d+ )
    )?
    (?: (?P<point>[.,]) (?P<decimals>\d+) )?
    """,
    re.VERBOSE,
)
_DECIMAL = re.compile(r"\d+(?:[.,]\d+)?|[.,]\d+")


def _strip_sign(text: str) -> str:
    text = text.strip()
    if text.startswith(("-", "\u2212")):
        raise UserError("must not be negative")
    return text


def parse_amount(text: str) -> Decimal:
    """Read an amount of money: 400000, 400 000, 400.000, 1.234,56, €1,234.56.

    A dot or comma followed by exactly three digits separates thousands. Otherwise the last
    separator is the decimal point.
    """
    number = _strip_sign(text)
    if number and unicodedata.category(number[0]) == "Sc":
        number = _strip_sign(number[1:])
    elif number and unicodedata.category(number[-1]) == "Sc":
        number = number[:-1].rstrip()

    match = _AMOUNT.fullmatch(number)
    valid = bool(number and match)
    if valid and match["grouped"]:
        valid = match["point"] != match["group"]
    if valid and len(match["decimals"] or "") == 3:
        # Three digits separate thousands, but 4000.000 and 1.234,567 are not grouped
        # correctly: do not guess. 0.500 is clear.
        valid = not match["grouped"] and (match["plain"] or "0") == "0"
    if not valid:
        raise UserError(
            '"{text}" is not an amount; write it like 400000 or 1234.56', text=text.strip()
        )

    whole = re.sub(r"\D", "", match["grouped"] or match["plain"] or "0")
    return Decimal(f"{whole}.{match['decimals'] or 0}")


def parse_decimal(text: str) -> Decimal:
    """Read a rate or a number of years: 6.5, 6,5 or 6.5%. Never has thousands separators."""
    number = _strip_sign(text).removesuffix("%").rstrip()
    if not _DECIMAL.fullmatch(number):
        raise UserError('"{text}" is not a number; write it like 6.5', text=text.strip())
    return Decimal(number.replace(",", "."))

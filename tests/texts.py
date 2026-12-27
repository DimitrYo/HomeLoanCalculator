"""Collect every text the page can show, to check that it is translated."""

import ast
import re
from html.parser import HTMLParser
from importlib.resources import files

FOLDER = files("home_loan_calculator")
PAGE = FOLDER.joinpath("page.html").read_text("utf-8")
SCRIPT = PAGE[PAGE.index('"use strict";') :]
STRING = r'"((?:[^"\\]|\\.)*)"'


class _Texts(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.found: set[str] = set()
        self.skip = False

    def handle_starttag(self, tag, attributes):
        self.skip = tag in ("script", "style")
        self.found |= {value for name, value in attributes if name == "aria-label"}

    def handle_endtag(self, tag):
        self.skip = False

    def handle_data(self, data):
        if not self.skip and re.search("[a-z]", data):
            self.found.add(data.strip())


def in_the_html() -> set[str]:
    parser = _Texts()
    parser.feed(PAGE)
    return parser.found - {"English", "Deutsch"}


def _calls(name: str):
    """The source of the arguments of each call of `name` in the script."""
    for match in re.finditer(rf"(?<![\w.]){name}\(", SCRIPT):
        depth, end = 1, match.end()
        while depth:
            depth += {"(": 1, ")": -1}.get(SCRIPT[end], 0)
            end += 1
        yield SCRIPT[match.end() : end - 1]


def in_the_script() -> set[str]:
    found = set()
    for source in _calls("t"):
        source = re.sub(r'"\s*\+\s*"', "", source)
        # Without the values, which may hold calls of their own.
        found |= set(re.findall(STRING, source.split(", {")[0]))
    for name in ("QUESTIONS", "RULES", "NAMES", "STATUS"):
        block = re.search(rf"const {name} = {{(.*?)}};", SCRIPT, re.DOTALL)[1]
        found |= set(re.findall(rf": {STRING}", block))
    for start, end in (("const parts = [", ".filter"), ('for (const title of ["Offer"', "el(")):
        block = SCRIPT[SCRIPT.index(start) :]
        found |= set(re.findall(STRING, block[: block.index(end)]))
    found |= {"Year", "Month", "Payment", "Principal", "Interest", "Extra", "Balance"}
    found |= set(re.findall(rf"winner\([^\"]*?{STRING}", SCRIPT))
    return {text for text in found if re.search("[A-Za-z]{2}", text)} - {"gross", "aria-label"}


def in_the_errors() -> set[str]:
    found = set()
    for file in FOLDER.iterdir():
        if not file.name.endswith(".py"):
            continue
        for node in ast.walk(ast.parse(file.read_text("utf-8"))):
            if (
                isinstance(node, ast.Call)
                and getattr(node.func, "id", "") in ("LoanError", "UserError")
                and isinstance(node.args[0], ast.Constant)
            ):
                found.add(node.args[0].value)
    # Two texts that are put together or sent in another way.
    hint = re.search(r'hint = "(.*?)"', FOLDER.joinpath("mortgage.py").read_text("utf-8"))[1]
    found |= {f"{text}; {hint}" for text in found if text.startswith("a payment of")}
    found.add(re.search(r'message = "(.*?)"', FOLDER.joinpath("web.py").read_text("utf-8"))[1])
    # Only for Python code; the page cannot cause these.
    return {text for text in found if not text.startswith(("{", "the type must"))}

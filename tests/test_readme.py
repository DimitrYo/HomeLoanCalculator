import re
import shlex
from pathlib import Path

import pytest

from home_loan_calculator.cli import main

README = Path(__file__).parents[1].joinpath("README.md").read_text("utf-8")
EXAMPLES = re.findall(r"```sh\nhomeloan ([^\n]+)\n```\n\n```text\n(.*?)\n```", README, re.DOTALL)


def test_there_are_examples():
    assert len(EXAMPLES) >= 3


@pytest.mark.parametrize(("command", "output"), EXAMPLES)
def test_example_output_is_current(capsys, command, output):
    assert main(shlex.split(command)) == 0
    assert capsys.readouterr().out.rstrip() == output

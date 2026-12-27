import re
import shlex
from pathlib import Path

import pytest

from home_loan_calculator.cli import main

ROOT = Path(__file__).parents[1]
README = ROOT.joinpath("README.md").read_text("utf-8")
EXAMPLES = re.findall(r"```sh\nhomeloan ([^\n]+)\n```\n\n```text\n(.*?)\n```", README, re.DOTALL)


def test_there_are_examples():
    assert len(EXAMPLES) >= 3


@pytest.mark.parametrize(("command", "output"), EXAMPLES)
def test_example_output_is_current(capsys, command, output):
    assert main(shlex.split(command)) == 0
    assert capsys.readouterr().out.rstrip() == output


def commands(text):
    blocks = re.findall(r"```\w*\n(.*?)```", text, re.DOTALL)
    return [re.sub(r"(?m)^ +", "", block) for block in blocks]


@pytest.mark.parametrize("name", ["README.de.md", "README.uk.md"])
def test_translated_readme_has_the_same_commands(name):
    translated = ROOT.joinpath(name).read_text("utf-8")
    # The part for programmers, at the end, is only in English.
    same = commands(README[: README.index("<summary>JSON and Python</summary>")])
    assert commands(translated) == same
    options = [set(re.findall(r"`--[a-z0-9-]+", text)) for text in (translated, README)]
    assert options[0] == options[1]

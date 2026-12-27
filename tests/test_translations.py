import json
import re

import pytest
import texts

TRANSLATIONS = json.loads(texts.FOLDER.joinpath("translations.json").read_text("utf-8"))
NEEDED = texts.in_the_html() | texts.in_the_script() | texts.in_the_errors()


@pytest.mark.parametrize("language", ["de", "uk"])
def test_every_text_is_translated(language):
    assert len(NEEDED) > 150
    assert TRANSLATIONS[language].keys() == NEEDED


@pytest.mark.parametrize("language", ["de", "uk"])
def test_translations_keep_the_values(language):
    for text, translated in TRANSLATIONS[language].items():
        assert translated
        assert sorted(re.findall(r"{\w+}", text)) == sorted(re.findall(r"{\w+}", translated)), text

import json
import re
import threading
from http import HTTPStatus
from importlib.resources import files
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qsl
from urllib.request import urlopen

import pytest

from home_loan_calculator import cli, web

PAGE = files("home_loan_calculator").joinpath("page.html").read_text("utf-8")
QUESTIONS = [
    "home-price=400000&down-payment=20%25&interest=6.5&years=30&extra=300&property-tax=4800",
    "payment=2500&interest=6.5&years=30&insurance=1800",
    "home-price=400000&down-payment=10%25&interest=6.5&payment=2500&mortgage-insurance=0.5",
    "home-price=400000&interest=3&years=20&type=diff&rate-change-after=10&later-rate=6,5",
    "home-price=400000&interest=3&years=20&fee=900&fee-percent=1&fee-monthly=5&fee-yearly=60",
    "home-price=400000&down-payment=5%25&interest=3&years=40&country=AT&income=4000&first-home=yes",
]


@pytest.fixture(scope="module")
def address():
    with web.open_server(0) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        yield f"http://127.0.0.1:{server.server_port}"
        server.shutdown()


def get(url):
    with urlopen(url, timeout=10) as response:
        return response.headers.get_content_type(), response.read().decode()


def test_page(address):
    kind, body = get(address)
    assert kind == "text/html"
    assert "Your numbers are not sent anywhere" in body


@pytest.mark.parametrize("query", QUESTIONS)
def test_page_and_command_line_give_the_same_json(address, capsys, query):
    options = [f"--{name}={value}" for name, value in parse_qsl(query)]
    cli.main([*options, "--format", "json", "--schedule"])
    assert json.loads(get(f"{address}/calculate?{query}&mode=ignored")[1]) == json.loads(
        capsys.readouterr().out
    )


def test_figures_the_page_shows(address):
    result = json.loads(get(f"{address}/calculate?{QUESTIONS[0]}")[1])
    assert result["down_payment_percent"] == 20
    assert len(result["balances_without_extra"]) == 360 > len(result["schedule"])
    assert result["first_month_total"] == pytest.approx(result["first_payment"] + 400)


def test_page_uses_only_known_names(address):
    fields = set(re.findall(r'<(?:input|select)[^>]*\bname="([\w-]+)"', PAGE)) - {"mode"}
    # The programme only fills in other fields.
    assert fields - {"scheme", "scheme-age"} == web.OPTIONS

    known = set()
    for query in QUESTIONS:
        known |= json.loads(get(f"{address}/calculate?{query}")[1]).keys()
    used = set(re.findall(r"\bresult\.(\w+)", PAGE))
    assert used
    assert used <= known


def test_page_holds_the_translations_and_countries(address):
    text = re.search(r'id="data">(.*?)</script>', get(address)[1], re.DOTALL)[1]
    data = json.loads(text)
    assert data["translations"].keys() == {"de", "uk"}
    assert len(data["countries"]) == 28
    assert len(data["eoselia"]["groups"]) == 9


def test_errors_can_be_translated(address):
    body = get_error(f"{address}/calculate?home-price=abc&interest=5&years=1")[1]
    assert body["template"].startswith('"{text}" is not an amount')
    assert body["values"] == {"text": "abc"}
    body = get_error(f"{address}/calculate?home-price=1000&interest=10&payment=5&extra=1")[1]
    assert body["values"] == {"payment": 5, "interest": 8.33}


def test_example_links_work(address):
    links = re.findall(r'href="\?([^"]+)"', PAGE)
    assert len(links) == 4
    for link in links:
        assert json.loads(get(f"{address}/calculate?{link.replace('&amp;', '&')}")[1])["schedule"]


def test_csv(address):
    kind, body = get(f"{address}/schedule.csv?payment=100&interest=0&years=1")
    assert kind == "text/csv"
    assert body.splitlines()[-1] == "12,100.00,100.00,0.00,0.00,0.00"


def get_error(url):
    with pytest.raises(HTTPError) as error:
        urlopen(url, timeout=10)
    return error.value.code, json.load(error.value)


@pytest.mark.parametrize(
    ("query", "field", "message"),
    [
        ("home-price=abc&interest=5&years=1", "home-price", '"abc" is not an amount'),
        ("home-price=400+00&interest=5&years=1", "home-price", "is not an amount"),
        ("home-price=1000&interest=6+5&years=1", "interest", "is not a number"),
        ("home-price=1000&interest=5&years=360", "years", "between 1 month and 100 years"),
        ("home-price=1000&down-payment=1000&interest=5&years=1", "down-payment", "smaller"),
        ("home-price=1000&interest=10&payment=5", "payment", "never repays"),
        ("home-price=1000&interest=10&payment=5&extra=90", "payment", "leaves out the extra"),
        ("payment=1&mortgage-insurance=1&interest=5&years=1", "home-price", "needs a home price"),
        ("home-price=1000&interest=5&years=9&later-rate=6", "rate-change-after", "also enter"),
        ("home-price=1000&interest=5&years=9&rate-change-after=5", "later-rate", "also enter"),
        (
            "home-price=1000&interest=5&years=5&rate-change-after=5&later-rate=6",
            "rate-change-after",
            "before the loan ends",
        ),
        ("interest=5", None, "exactly two"),
        ("help=1", "interest", "enter the interest rate"),
    ],
)
def test_errors_name_the_field(address, query, field, message):
    code, body = get_error(f"{address}/calculate?{query}")
    assert code == HTTPStatus.BAD_REQUEST
    assert body["field"] == field
    assert message in body["error"]
    assert "--" not in body["error"]


def test_unexpected_failure_is_not_silent(address, monkeypatch, capsys):
    monkeypatch.setattr(web, "calculate", lambda *args, **options: 1 / 0)
    code, body = get_error(f"{address}/calculate?interest=5")
    assert code == HTTPStatus.INTERNAL_SERVER_ERROR
    assert "something went wrong" in body["error"]
    assert "ZeroDivisionError" in capsys.readouterr().err


def test_unknown_path(address):
    with pytest.raises(HTTPError) as error:
        urlopen(f"{address}/../pyproject.toml", timeout=10)
    assert error.value.code == HTTPStatus.NOT_FOUND


def test_used_port_falls_back_to_a_free_one(monkeypatch, capsys):
    with web.open_server(0) as first:
        monkeypatch.setattr(web, "DEFAULT_PORT", first.server_port)
        with web.open_server() as second:
            assert second.server_port != first.server_port
        assert "is in use" in capsys.readouterr().out


def test_used_explicit_port_is_an_error(capsys):
    with web.open_server(0) as first, pytest.raises(SystemExit) as exit_info:
        web.main(["--no-browser", "--port", str(first.server_port)])
    assert exit_info.value.code == 2
    assert "Try another --port" in capsys.readouterr().err


@pytest.mark.parametrize("port", ["99999", "-1", "abc"])
def test_invalid_port(port):
    with pytest.raises(SystemExit):
        web.main([f"--port={port}"])


def test_start_message(monkeypatch, capsys):
    def stop(server, *args):
        raise KeyboardInterrupt

    monkeypatch.setattr(web.Server, "serve_forever", stop)
    opened = []
    monkeypatch.setattr(web.webbrowser, "open", opened.append)
    assert web.main(["--port", "0"]) == 0
    out = capsys.readouterr().out
    assert opened[0] in out
    assert "Keep this window open" in out
    assert "Stopped." in out


def test_usual_port_matches_the_readme():
    readme = Path(__file__).parents[1].joinpath("README.md").read_text("utf-8")
    assert f"http://127.0.0.1:{web.DEFAULT_PORT}/" in readme


def test_browser_leaving_during_an_error_is_quiet(monkeypatch):
    def leave(*args):
        raise ConnectionAbortedError

    handler = web.Handler.__new__(web.Handler)
    handler.path = "/calculate"
    monkeypatch.setattr(handler, "_send", leave)
    handler.do_GET()

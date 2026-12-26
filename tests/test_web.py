import json
import threading
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from home_loan_calculator.web import Handler


@pytest.fixture(scope="module")
def address():
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        yield f"http://127.0.0.1:{server.server_port}"
        server.shutdown()


def test_page(address):
    with urlopen(address) as response:
        assert response.headers.get_content_type() == "text/html"
        assert b"Home loan calculator" in response.read()


def test_calculate_uses_the_command_line_options(address):
    query = "home-price=400000&down-payment=20%25&interest=6.5&years=30&extra=300&mode=payment"
    with urlopen(f"{address}/calculate?{query}") as response:
        result = json.load(response)
    assert ["Loan amount", "320,000.00"] in result["rows"]
    assert result["schedule"][-1]["balance"] == 0
    assert len(result["schedule"]) < len(result["balances_without_extra"]) == 360


def test_csv(address):
    with urlopen(f"{address}/schedule.csv?payment=100&interest=0&years=1") as response:
        assert response.headers.get_content_type() == "text/csv"
        assert response.read().decode().splitlines()[-1] == "12,100.00,100.00,0.00,0.00,0.00"


@pytest.mark.parametrize(
    ("query", "message"),
    [
        ("home-price=abc&interest=5&years=1", "argument --home-price: 'abc' is not a number"),
        ("home-price=1000&interest=10&payment=5", "never repays"),
        ("help=1", "required"),
    ],
)
def test_errors_are_explained(address, query, message):
    with pytest.raises(HTTPError) as error:
        urlopen(f"{address}/calculate?{query}")
    assert error.value.code == 400
    assert message in json.load(error.value)["error"]


def test_unknown_path(address):
    with pytest.raises(HTTPError) as error:
        urlopen(f"{address}/../pyproject.toml")
    assert error.value.code == 404

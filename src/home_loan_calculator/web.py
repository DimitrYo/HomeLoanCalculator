"""Browser interface, served from this computer only."""

import argparse
import contextlib
import io
import json
import os
import socket
import sys
import traceback
import webbrowser
from collections.abc import Sequence
from functools import cache
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from urllib.parse import parse_qsl, urlsplit

from . import countries
from .cli import build_parser, calculate, write_csv
from .loan import Loan, LoanError
from .messages import UserError

# HOME on a phone keypad. A fixed port keeps bookmarks and reloads working.
DEFAULT_PORT = 4663
# The command-line options the page may set. Its form fields have the same names.
OPTIONS = {
    "type",
    "interest",
    "home-price",
    "down-payment",
    "years",
    "payment",
    "extra",
    "rate-change-after",
    "later-rate",
    "rate-change-after-2",
    "later-rate-2",
    "country",
    "income",
    "other-loans",
    "first-home",
    "purchase-tax",
    "property-tax",
    "insurance",
    "mortgage-insurance",
    "fee",
    "fee-percent",
    "fee-monthly",
    "fee-yearly",
}
CONTENT_SECURITY_POLICY = (
    "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
    "connect-src 'self'; img-src data:; base-uri 'none'; frame-ancestors 'none'"
)


class _Parser(argparse.ArgumentParser):
    """Raise errors for the page instead of printing them and exiting."""

    def __init__(self, **options: object) -> None:
        super().__init__(**options, exit_on_error=False)

    def error(self, message: str):
        raise LoanError(message)


def calculate_query(query: str) -> tuple[Loan, dict]:
    """Read a query string as if its fields were command-line options."""
    values = {name: value for name, value in parse_qsl(query) if name in OPTIONS}
    if "interest" not in values:
        raise LoanError("enter the interest rate", "interest")
    try:
        args = build_parser(_Parser).parse_args(
            [f"--{name}={value}" for name, value in values.items()]
        )
    except argparse.ArgumentError as error:
        field = error.argument_name.removeprefix("--")
        # The option's own error can be translated; argparse only keeps its text.
        cause = getattr(error.__context__, "__cause__", None)
        if isinstance(cause, UserError):
            raise LoanError(cause.template, field, **cause.values) from None
        raise LoanError("{message}", field, message=error.message) from None
    return calculate(args, include_schedule=True)


@cache
def page() -> str:
    """The page, with the translations and the names of the countries in it."""
    folder = files(__package__)
    data = {
        "translations": json.loads(folder.joinpath("translations.json").read_text("utf-8")),
        "countries": {
            code: {
                "income": countries.income_kind(code),
                "currency": countries.load(code)["currency"],
            }
            for code in countries.CODES
        },
        "eoselia": json.loads(folder.joinpath("eoselia.json").read_text("utf-8")),
    }
    text = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return folder.joinpath("page.html").read_text("utf-8").replace("{{data}}", text)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        # The browser may leave before it has the answer.
        with contextlib.suppress(ConnectionError):
            self._answer_or_explain()

    def _answer_or_explain(self) -> None:
        try:
            self._answer()
        except LoanError as error:
            field = error.field and error.field.replace("_", "-")
            details = {"field": field, "template": error.template, "values": error.values}
            self._send_json({"error": str(error), **details}, HTTPStatus.BAD_REQUEST)
        except ConnectionError:
            raise
        except Exception:
            traceback.print_exc()
            message = "something went wrong; the details are in the calculator's window"
            answer = {"error": message, "field": None, "template": message}
            self._send_json(answer, HTTPStatus.INTERNAL_SERVER_ERROR)

    def _answer(self) -> None:
        url = urlsplit(self.path)
        if url.path == "/":
            self._send(page(), "text/html")
        elif url.path == "/calculate":
            self._send_json(calculate_query(url.query)[1])
        elif url.path == "/schedule.csv":
            output = io.StringIO()
            write_csv(calculate_query(url.query)[0].schedule, output)
            self._send(output.getvalue(), "text/csv")
        else:
            self.send_error(HTTPStatus.NOT_FOUND)

    def _send_json(self, data: dict, status: HTTPStatus = HTTPStatus.OK) -> None:
        self._send(json.dumps(data, default=float), "application/json", status)

    def _send(self, text: str, content_type: str, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = text.encode()
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", CONTENT_SECURITY_POLICY)
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        """Keep the terminal quiet."""


class Server(ThreadingHTTPServer):
    # On Windows, address reuse would let two programs share the port without an error.
    allow_reuse_address = os.name != "nt"

    def server_bind(self) -> None:
        if os.name == "nt":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def open_server(port: int | None = None) -> Server:
    """Listen on `port`, or on the usual port and otherwise any free one."""
    if port is not None:
        return Server(("127.0.0.1", port), Handler)
    try:
        return Server(("127.0.0.1", DEFAULT_PORT), Handler)
    except OSError:
        print(f"Port {DEFAULT_PORT} is in use, perhaps by another copy of the calculator.")
        return Server(("127.0.0.1", 0), Handler)


def _port(text: str) -> int:
    if not text.isascii() or not text.isdigit() or int(text) > 65535:
        raise argparse.ArgumentTypeError("must be a number from 0 to 65535")
    return int(text)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="homeloan-web", description="Open the home loan calculator in your browser."
    )
    parser.add_argument(
        "--port", type=_port, help=f"port to use (default: {DEFAULT_PORT}, or a free one)"
    )
    parser.add_argument("--no-browser", action="store_true", help="only print the address")
    args = parser.parse_args(argv)

    try:
        server = open_server(args.port)
    except OSError as error:
        parser.error(f"cannot use port {args.port}: {error.strerror}. Try another --port.")
    with server:
        address = f"http://127.0.0.1:{server.server_port}/"
        print(f"Home loan calculator: {address}")
        print(
            "Keep this window open while you use the calculator. Press Ctrl+C to stop.", flush=True
        )
        if not args.no_browser:
            webbrowser.open(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Stopped.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

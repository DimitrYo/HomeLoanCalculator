"""Browser interface, served from this computer only."""

import argparse
import io
import json
import webbrowser
from collections.abc import Sequence
from dataclasses import asdict, replace
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from urllib.parse import parse_qsl, urlsplit

from .cli import build_parser, resolve_loan, summarize, summary_rows, write_csv
from .loan import ZERO, Loan, LoanError

# The command-line options the page may set.
OPTIONS = {
    "type",
    "interest",
    "home-price",
    "down-payment",
    "years",
    "payment",
    "extra",
    "property-tax",
    "insurance",
    "mortgage-insurance",
}
CONTENT_SECURITY_POLICY = (
    "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
    "connect-src 'self'; img-src data:; base-uri 'none'; frame-ancestors 'none'"
)


class _Parser(argparse.ArgumentParser):
    def error(self, message: str):
        raise LoanError(message)


def parse_query(query: str) -> tuple[argparse.Namespace, Loan]:
    """Read a query string as if its fields were command-line options."""
    argv = [f"--{name}={value}" for name, value in parse_qsl(query) if name in OPTIONS]
    args = build_parser(_Parser).parse_args(argv)
    return args, resolve_loan(args)


def calculate(query: str) -> dict:
    args, loan = parse_query(query)
    result = {
        "rows": summary_rows(summarize(args, loan)),
        "principal": loan.principal,
        "schedule": [asdict(row) for row in loan.schedule],
    }
    if loan.extra:
        regular = replace(loan, extra=ZERO)
        result["balances_without_extra"] = [row.balance for row in regular.schedule]
    return result


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        url = urlsplit(self.path)
        try:
            if url.path == "/":
                page = files(__package__).joinpath("page.html").read_text("utf-8")
                self._send(page, "text/html")
            elif url.path == "/calculate":
                self._send(json.dumps(calculate(url.query), default=float), "application/json")
            elif url.path == "/schedule.csv":
                output = io.StringIO()
                write_csv(parse_query(url.query)[1].schedule, output)
                self._send(output.getvalue(), "text/csv")
            else:
                self.send_error(HTTPStatus.NOT_FOUND)
        except LoanError as error:
            body = json.dumps({"error": str(error)})
            self._send(body, "application/json", HTTPStatus.BAD_REQUEST)

    def _send(self, text: str, content_type: str, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = text.encode()
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", CONTENT_SECURITY_POLICY)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        """Keep the terminal quiet."""


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="homeloan-web", description="Open the home loan calculator in your browser."
    )
    parser.add_argument("--port", type=int, default=0, help="port to use (default: any free port)")
    parser.add_argument("--no-browser", action="store_true", help="only print the address")
    args = parser.parse_args(argv)

    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        address = f"http://127.0.0.1:{server.server_port}/"
        print(f"Home loan calculator: {address}\nPress Ctrl+C to stop.", flush=True)
        if not args.no_browser:
            webbrowser.open(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Stopped.")
    return 0

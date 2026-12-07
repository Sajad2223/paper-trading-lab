"""One supervised, automatic AAPL paper order. No live host or recurring schedule."""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from getpass import GetPassWarning
from http.client import HTTPException, HTTPSConnection
from pathlib import Path

from paper_balance import private_paper_keys


TICKET = {
    "client_order_id": "first-paper-trial-aapl-001", "symbol": "AAPL",
    "side": "buy", "qty": "1", "type": "limit", "limit_price": "350.00",
    "time_in_force": "day", "extended_hours": False,
}
LOOKUP = "/v2/orders:by_client_order_id?client_order_id=" + TICKET["client_order_id"]
RECEIPT = Path(__file__).resolve().parent / "results" / "first_paper_order.txt"
POLL_SECONDS = 15
STOP_STATES = {"filled", "canceled", "expired", "rejected", "replaced", "done_for_day",
               "suspended", "calculated"}


def paper_request(keys, method, path, payload=None):
    """Use only the encrypted paper endpoint; do not redirect or retry."""
    connection = HTTPSConnection("paper-api.alpaca.markets", timeout=12)
    try:
        connection.request(method, path, body=json.dumps(payload) if payload else None, headers={
            "APCA-API-KEY-ID": keys[0], "APCA-API-SECRET-KEY": keys[1],
            "Content-Type": "application/json", "Accept": "application/json",
        })
        response = connection.getresponse()
        if method == "GET" and path == LOOKUP and response.status == 404:
            return None
        if response.status not in (200, 201):
            raise RuntimeError(f"Alpaca returned HTTP {response.status}. No automatic retry.")
        return json.load(response)
    finally:
        connection.close()


def run_trial(keys, receipt: Path) -> None:
    order = paper_request(keys, "GET", LOOKUP)
    if order is None:
        if receipt.exists():
            raise RuntimeError("A previous attempt is recorded; not sending again. Check Paper Orders.")
        account = paper_request(keys, "GET", "/v2/account")
        cash = Decimal(account["cash"])
        if (account["status"] != "ACTIVE" or account["currency"] != "USD"
                or account["trading_blocked"] is not False or account["account_blocked"] is not False
                or not cash.is_finite() or cash < Decimal(TICKET["limit_price"])):
            raise RuntimeError("Account is not eligible or has insufficient paper cash. No order sent.")
        positions = paper_request(keys, "GET", "/v2/positions")
        open_orders = paper_request(keys, "GET", "/v2/orders?status=open&symbols=AAPL&limit=1")
        if not isinstance(positions, list) or not isinstance(open_orders, list):
            raise RuntimeError("Could not verify positions and orders. No order sent.")
        if any(position["symbol"] == "AAPL" for position in positions) or open_orders:
            raise RuntimeError("There is already an AAPL position or open order. No order sent.")
        clock = paper_request(keys, "GET", "/v2/clock")
        if clock["is_open"] is not True:
            print("Regular session closed. No order sent or queued.")
            return
        close_time = datetime.fromisoformat(clock["next_close"].replace("Z", "+00:00"))
        timestamp = datetime.fromisoformat(clock["timestamp"].replace("Z", "+00:00"))
        if (close_time - timestamp).total_seconds() < 60:
            print("Too close to the session end. No order sent or queued.")
            return
        receipt.parent.mkdir(parents=True, exist_ok=True)
        with receipt.open("x", encoding="utf-8") as output:
            output.write(f"{datetime.now(timezone.utc).isoformat()} | PAPER submit attempt | "
                         f"{json.dumps(TICKET)}\n")
            output.flush()
            os.fsync(output.fileno())
        order = paper_request(keys, "POST", "/v2/orders", TICKET)
    else:
        print("Found this trial at Alpaca. Monitoring only; no new order.")

    previous = None
    while True:
        if not isinstance(order, dict) or order.get("client_order_id") != TICKET["client_order_id"]:
            raise RuntimeError("Cannot verify the order. Check Paper Orders; do not resubmit.")
        state = order["status"]
        detail = f"{state} | filled {order['filled_qty']} of 1 | average price: {order.get('filled_avg_price') or '—'}"
        if detail != previous:
            print(detail, flush=True)
            receipt.parent.mkdir(parents=True, exist_ok=True)
            with receipt.open("a", encoding="utf-8") as output:
                output.write(f"{datetime.now(timezone.utc).isoformat()} | {detail}\n")
            previous = detail
        if state in STOP_STATES:
            return
        time.sleep(POLL_SECONDS)
        order = paper_request(keys, "GET", LOOKUP)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paper", action="store_true", help="submit the single paper ticket or monitor it")
    args = parser.parse_args()
    print("Paper trial: buy 1 AAPL, limit $350.00, regular session only, DAY.")
    if not args.paper:
        print("Preview only. No broker connection or order.")
        return
    print("Use replacement PAPER keys only. Ctrl+C stops monitoring, not an open order.")
    try:
        run_trial(private_paper_keys(), RECEIPT)
    except (KeyboardInterrupt, EOFError, GetPassWarning):
        sys.exit("Stopped. Check Alpaca Paper Orders; an open order is not canceled by exiting.")
    except (OSError, HTTPException, ValueError, InvalidOperation, KeyError, TypeError):
        sys.exit("Could not verify the trial. Check Alpaca Paper Orders. Do not submit manually.")
    except RuntimeError as error:
        sys.exit(f"{error} If a submit was attempted, check Alpaca Paper Orders.")


if __name__ == "__main__":
    main()

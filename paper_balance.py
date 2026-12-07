"""Read the Alpaca paper cash balance once, without storing credentials."""

import json
import sys
import warnings
from decimal import Decimal, InvalidOperation
from getpass import GetPassWarning, getpass
from http.client import HTTPException, HTTPSConnection


def read_paper_cash(key_id: str, secret: str) -> Decimal:
    connection = HTTPSConnection("paper-api.alpaca.markets", timeout=15)
    try:
        connection.request("GET", "/v2/account", headers={
            "APCA-API-KEY-ID": key_id,
            "APCA-API-SECRET-KEY": secret,
            "Accept": "application/json",
        })
        response = connection.getresponse()
        if response.status in (401, 403):
            raise ValueError("Access denied. Check that both keys belong to the same paper account.")
        if response.status != 200:
            raise ValueError(f"Alpaca returned HTTP {response.status}. No balance was read.")
        try:
            account = json.load(response)
            cash = Decimal(account["cash"])
            if account["currency"] != "USD" or not cash.is_finite():
                raise ValueError
        except (ValueError, TypeError, KeyError, InvalidOperation):
            raise ValueError("Alpaca did not return a valid USD cash balance.") from None
        return cash
    finally:
        connection.close()


def private_paper_keys() -> tuple[str, str]:
    if not sys.stdin.isatty():
        sys.exit("Run this in your own Terminal so both key prompts stay private.")
    with warnings.catch_warnings():
        warnings.simplefilter("error", GetPassWarning)
        key_id = getpass("Paper Key ID (hidden): ").strip()
        secret = getpass("Paper Secret Key (hidden): ").strip()
    if not all(key.isascii() and key.isalnum() for key in (key_id, secret)):
        sys.exit("Invalid key format. Paste just the two values from your paper dashboard.")
    return key_id, secret


def main() -> None:
    try:
        key_id, secret = private_paper_keys()
        cash = read_paper_cash(key_id, secret)
    except (KeyboardInterrupt, EOFError, GetPassWarning):
        sys.exit("Private input unavailable or canceled. No balance was read.")
    except (OSError, HTTPException):
        sys.exit("Could not securely reach Alpaca. Check your internet connection and try again.")
    except ValueError as error:
        sys.exit(str(error))
    print(f"Connected to Alpaca Paper Trading. Paper cash: ${cash:,.2f}. No orders placed.")


if __name__ == "__main__":
    main()

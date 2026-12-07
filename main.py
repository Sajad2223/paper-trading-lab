"""Replay a fictional stock with pretend cash. No broker or network connection."""

from pathlib import Path


STARTING_CENTS = 100_000
FEE_CENTS = 10
LOOKBACK = 3
REPORT = Path(__file__).resolve().parent / "results" / "first_simulation.txt"
DEMO_PRICES = (  # Opening and closing prices, in whole dollars, for each fictional day.
    (100, 100), (100, 101), (101, 102), (103, 104), (104, 99),
    (98, 98), (98, 101), (102, 103), (103, 100), (100, 99),
)


def money(cents: int) -> str:
    return f"{'-' if cents < 0 else ''}${abs(cents) // 100:,}.{abs(cents) % 100:02d}"


def simulate(prices: tuple[tuple[int, int], ...]) -> str:
    """Execute yesterday's target at today's open, then mark the account at the close."""
    cash = STARTING_CENTS
    shares = target = trades = 0
    equity = cash
    closes = []
    lines = [
        "OFFLINE SIMULATION | Fictional prices, not market data. No orders are sent.",
        f"Start: {money(cash)} | Maximum: 1 share | Assumed cost per trade: {money(FEE_CENTS)}",
        f"After {LOOKBACK} closes, target 1 share if the close is above its trailing average, else 0.",
        "The next opening price is used for trades. Equity = cash + shares at the closing price.",
        "", "Day  Open  Close  Action at open   Cash       Shares    Equity      Next target",
    ]
    for day, (opening, closing) in enumerate(prices, start=1):
        opening_cents = opening * 100
        action = "Hold"
        if target > shares:
            if cash >= opening_cents + FEE_CENTS:
                cash -= opening_cents + FEE_CENTS
                shares = 1
                trades += 1
                action = "Buy 1"
            else:
                action = "Skip: low cash"
        elif target < shares:
            cash += opening_cents - FEE_CENTS
            shares = 0
            trades += 1
            action = "Sell 1"

        equity = cash + shares * closing * 100
        closes.append(closing)
        ready = len(closes) >= LOOKBACK
        if ready:
            target = int(closing * LOOKBACK > sum(closes[-LOOKBACK:]))
        lines.append(
            f"{day:>3}  {opening:>4}  {closing:>5}  {action:<15}  {money(cash):>9}  "
            f"{shares:>4}     {money(equity):>9}   {target if ready else 'warming up'}"
        )

    lines.extend([
        "", f"End: {money(equity)} | Change: {money(equity - STARTING_CENTS)} | "
        f"Trades: {trades} | Assumed costs: {money(trades * FEE_CENTS)}",
        f"Holding only cash would end at {money(STARTING_CENTS)} (no interest assumed).",
    ])
    return "\n".join(lines) + "\n"


def main() -> None:
    report = simulate(DEMO_PRICES)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(report, encoding="utf-8")
    print(report, end="")
    print(f"Saved to {REPORT}")


if __name__ == "__main__":
    main()

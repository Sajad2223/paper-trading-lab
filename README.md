# Paper Trading Lab

Explore trading execution with an offline price simulation and separate Alpaca paper-account tools. The simulation models next-day execution, transaction costs and a cash baseline.

## Getting started

Python 3.9+; standard library only. The optional broker tools need an Alpaca paper account and credentials entered privately at runtime.

Run from the repository root:

```sh
python main.py
python paper_trial.py
```

## Project structure

`main.py` runs the offline lesson. `paper_balance.py` makes a read-only paper-account request. `paper_trial.py` previews a fixed one-share limit order by default; its explicit --paper mode can submit that paper order.

## Configuration

`main.py` uses invented prices and runs without an account. `paper_trial.py` previews a fixed paper-order ticket by default; the explicit `--paper` option can submit an order to an Alpaca paper account. Enter credentials privately at runtime. The stored ticket is an example configuration, not a current market recommendation.

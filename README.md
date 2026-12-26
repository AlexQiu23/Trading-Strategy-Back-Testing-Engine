**Trading Strategy Backtesting Engine**

A modular, event-driven backtesting framework written in Python for simulating and evaluating trading strategies on historical stock data. Built with object-oriented design principles so new strategies can be added without modifying the core engine.

**Overview**

This project simulates how a given trading strategy would have performed over historical stock data. It loops through each trading day bar by bar, lets the strategy decide whether to buy or sell, tracks the resulting portfolio value over time, and produces an equity curve that can be compared against a buy-and-hold benchmark.
The engine is designed around a clean separation of concerns:

  - **Data** — fetches historical price data via the yfinance API

  - **Portfolio** — tracks cash, positions, and equity over time

  - **Strategy** — an abstract base class defining the contract any trading strategy must follow

  - **Backtest** — orchestrates the event loop, feeding each bar/day to the strategy

**Implemented Strategies**

**SMA Crossover** — A trend-following strategy. Buys when the short-window simple moving average crosses above the long-window simple moving average (a "golden cross") and sells on the reverse crossover (a "death cross"). Default windows are 20 and 75 days.

**RSI Mean Reversion** — A mean-reverting strategy using the Relative Strength Index. Buys when RSI drops below the oversold threshold (default 30) and sells when RSI rises above the overbought threshold (default 70). Default RSI window is 14 days, following the standard convention from Wilder (1978).

New strategies can be plugged in by overriding the on_bar method. The core engine never needs to change.

**Order Execution**

To avoid lookahead bias, strategies never trade directly. When a strategy sees a signal at a bar's close, it places a pending order, and the engine fills that order at the **next bar's open price**. Position size is calculated at the fill price. An order placed on the final bar is never filled.

**Requirements**

- Python 3.10+
- pandas
- yfinance
- matplotlib
- fastapi and uvicorn (only for the service)

Install dependencies:

pip install pandas yfinance matplotlib fastapi uvicorn

**Running it as a service**

Backtests can also be submitted over HTTP. The API puts each job in a queue (a SQLite table), worker processes run them, and the results are saved for you to fetch.

Start the server and a worker together (Ctrl+C stops both):

    python start.py

Or run them in separate terminals with `python -m uvicorn api:app` and `python worker.py`. Run `python worker.py` in more terminals to add workers.

Then open http://127.0.0.1:8000 to run backtests from the web page.

The page uses these two endpoints, which you can also try at http://127.0.0.1:8000/docs:

- `POST /jobs` submits a backtest and returns a job id
- `GET /jobs/{id}` returns the job's status, plus its result once it's done

Run the tests with `python -m pytest` (needs pytest and httpx).

**Known Limitations**

The project is in active development. Current limitations I'm aware of:

- **No transaction costs**. Commissions and fees are not yet modeled. Adding even a modest 0.1% per-trade cost meaningfully impacts strategy returns and will be added.

- **Single ticker**. The engine currently backtests one ticker at a time. Multi-asset portfolios are not yet supported.

**How to run this project**

- **Run the default backtest:** Open main.py and run it

- **Configuring a Custom Backtest:** Edit the constants at the top of main.py to change ticker, date range, or starting cash









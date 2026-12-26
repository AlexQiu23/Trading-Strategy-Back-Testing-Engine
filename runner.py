import backtest
import portfolio
import strategy

#maps the name a user submits to the class that should run
STRATEGIES = {
    "sma": strategy.SMACrossover,
    "rsi": strategy.RSIStrategy,
}

def run_job(spec):
    """Run one backtest described by a dict and return the results as a dict."""
    name = spec["strategy"]
    if name not in STRATEGIES:
        raise ValueError(f"Unknown strategy: {name}")

    ticker = spec["ticker"].upper()
    starting_cash = spec["starting_cash"]

    p = portfolio.Portfolio(starting_cash)      #new portfolio every time, so jobs never share cash or positions
    s = STRATEGIES[name](p, **spec["params"])   #** turns {"short_window": 20} into short_window=20

    df = backtest.backtest(ticker, s, spec["start"], spec["end"])

    if len(p.equity_curve) == 0:                #no price data means the loop in backtest() never ran
        raise ValueError(f"No price data for {ticker} between {spec['start']} and {spec['end']}")

    final_value = p.equity_curve[-1]
    return {
        "final_value": round(final_value, 2),
        "total_return_pct": round((final_value - starting_cash) / starting_cash * 100, 2),
        "equity_curve": p.equity_curve,
        "dates": [day.strftime("%Y-%m-%d") for day in df.index],   #one date per equity value
    }

if __name__ == "__main__":
    result = run_job({
        "strategy": "sma",
        "params": {"short_window": 20, "long_window": 75},
        "ticker": "NVDA",
        "start": "2023-01-01",
        "end": "2024-01-01",
        "starting_cash": 100000,
    })
    print("Final value:", result["final_value"])
    print("Total return:", result["total_return_pct"], "%")
    print("Days in equity curve:", len(result["equity_curve"]))

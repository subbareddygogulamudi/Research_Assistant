import yfinance as yf


INDEX_SYMBOLS = {
    "nifty": "^NSEI",
    "nifty 50": "^NSEI",
    "sensex": "^BSESN",
    "bank nifty": "^NSEBANK",
    "s&p 500": "^GSPC",
    "sp500": "^GSPC",
    "s&p500": "^GSPC",
    "nasdaq": "^IXIC",
    "nasdaq composite": "^IXIC",
    "dow jones": "^DJI",
    "dow": "^DJI",
    "ftse 100": "^FTSE",
    "nikkei 225": "^N225",
    "hang seng": "^HSI",
}

DEFAULT_MARKET_SNAPSHOT = [
    "NIFTY",
    "SENSEX",
    "S&P 500",
    "NASDAQ",
]


def resolve_market_symbol(query: str) -> tuple[str | None, str | None]:
    normalized = " ".join(query.lower().split())
    for name, symbol in INDEX_SYMBOLS.items():
        if name in normalized:
            return symbol, name.title()
    return None, None


def get_market_overview(index_name: str) -> dict:
    """
    Fetch live data for a supported market index such as NIFTY, Sensex, S&P 500, or NASDAQ.
    """
    symbol, resolved_name = resolve_market_symbol(index_name)
    if not symbol:
        return {
            "error": (
                f"Unsupported market index '{index_name}'. "
                "Try NIFTY, Sensex, Bank Nifty, S&P 500, NASDAQ, or Dow Jones."
            )
        }

    try:
        market = yf.Ticker(symbol)
        info = market.info

        return {
            "index_name": info.get("longName") or resolved_name or index_name,
            "symbol": symbol,
            "current_price": info.get("currentPrice") or info.get("regularMarketPrice", "N/A"),
            "previous_close": info.get("previousClose", "N/A"),
            "open": info.get("open", "N/A"),
            "day_high": info.get("dayHigh", "N/A"),
            "day_low": info.get("dayLow", "N/A"),
            "52_week_high": info.get("fiftyTwoWeekHigh", "N/A"),
            "52_week_low": info.get("fiftyTwoWeekLow", "N/A"),
            "currency": info.get("currency", "N/A"),
            "exchange": info.get("exchange", "N/A"),
        }
    except Exception as exc:
        return {"error": f"Could not fetch market overview for {index_name}: {str(exc)}"}


def get_market_snapshot() -> dict:
    """
    Fetch a compact live snapshot for a few major market indices.
    """
    snapshot = []
    for name in DEFAULT_MARKET_SNAPSHOT:
        result = get_market_overview(name)
        if result.get("error"):
            continue
        snapshot.append(result)

    if not snapshot:
        return {"error": "Could not fetch a live stock market snapshot right now."}

    return {"markets": snapshot}

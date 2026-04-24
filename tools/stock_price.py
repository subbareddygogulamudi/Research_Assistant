import yfinance as yf


def _safe_get(mapping, key, default="N/A"):
    try:
        value = mapping.get(key, default)
    except Exception:
        return default
    return default if value is None else value


def get_stock_price(ticker: str) -> dict:
    """
    Fetch current stock price and key trading metrics for a given ticker.
    Uses multiple yfinance paths because `.info` can be unreliable in cloud deployments.
    """
    try:
        symbol = ticker.upper()
        stock = yf.Ticker(symbol)

        try:
            info = stock.info or {}
        except Exception:
            info = {}

        try:
            fast_info = stock.fast_info or {}
        except Exception:
            fast_info = {}

        try:
            history = stock.history(period="1mo", interval="1d", auto_adjust=False)
        except Exception:
            history = None

        latest_row = None
        previous_row = None
        if history is not None and not history.empty:
            latest_row = history.iloc[-1]
            if len(history.index) > 1:
                previous_row = history.iloc[-2]

        current_price = (
            _safe_get(info, "currentPrice", None)
            or _safe_get(info, "regularMarketPrice", None)
            or _safe_get(fast_info, "lastPrice", None)
            or (float(latest_row["Close"]) if latest_row is not None else "N/A")
        )
        previous_close = (
            _safe_get(info, "previousClose", None)
            or _safe_get(fast_info, "previousClose", None)
            or (float(previous_row["Close"]) if previous_row is not None else "N/A")
        )
        open_price = (
            _safe_get(info, "open", None)
            or _safe_get(fast_info, "open", None)
            or (float(latest_row["Open"]) if latest_row is not None else "N/A")
        )
        day_high = (
            _safe_get(info, "dayHigh", None)
            or _safe_get(fast_info, "dayHigh", None)
            or (float(latest_row["High"]) if latest_row is not None else "N/A")
        )
        day_low = (
            _safe_get(info, "dayLow", None)
            or _safe_get(fast_info, "dayLow", None)
            or (float(latest_row["Low"]) if latest_row is not None else "N/A")
        )
        week_high = (
            _safe_get(info, "fiftyTwoWeekHigh", None)
            or _safe_get(fast_info, "yearHigh", None)
            or "N/A"
        )
        week_low = (
            _safe_get(info, "fiftyTwoWeekLow", None)
            or _safe_get(fast_info, "yearLow", None)
            or "N/A"
        )
        volume = (
            _safe_get(info, "volume", None)
            or _safe_get(fast_info, "lastVolume", None)
            or (int(latest_row["Volume"]) if latest_row is not None else "N/A")
        )

        if current_price == "N/A":
            return {"error": f"Could not fetch stock price for {symbol}: no market data available."}

        company_name = (
            _safe_get(info, "longName", None)
            or _safe_get(info, "shortName", None)
            or symbol
        )

        return {
            "ticker": symbol,
            "company_name": company_name,
            "current_price": current_price,
            "previous_close": previous_close,
            "open": open_price,
            "day_high": day_high,
            "day_low": day_low,
            "52_week_high": week_high,
            "52_week_low": week_low,
            "volume": volume,
            "market_cap": _safe_get(info, "marketCap", "N/A"),
            "currency": _safe_get(info, "currency", _safe_get(fast_info, "currency", "N/A")),
            "exchange": _safe_get(info, "exchange", _safe_get(info, "fullExchangeName", "N/A")),
        }
    except Exception as exc:
        return {"error": f"Could not fetch stock price for {ticker}: {str(exc)}"}

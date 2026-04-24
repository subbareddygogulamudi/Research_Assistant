import yfinance as yf


def get_company_financials(ticker: str) -> dict:
    """
    Fetches fundamental financial data for a given ticker.
    """
    try:
        stock = yf.Ticker(ticker.upper())
        info = stock.info

        # Quarterly financials
        try:
            quarterly_financials = stock.quarterly_financials
            recent_revenue = None
            recent_net_income = None
            if not quarterly_financials.empty:
                if "Total Revenue" in quarterly_financials.index:
                    recent_revenue = int(quarterly_financials.loc["Total Revenue"].iloc[0])
                if "Net Income" in quarterly_financials.index:
                    recent_net_income = int(quarterly_financials.loc["Net Income"].iloc[0])
        except Exception:
            recent_revenue = None
            recent_net_income = None

        return {
            "ticker": ticker.upper(),
            "company_name": info.get("longName", "N/A"),
            "sector": info.get("sector", "N/A"),
            "industry": info.get("industry", "N/A"),
            "pe_ratio": info.get("trailingPE", "N/A"),
            "forward_pe": info.get("forwardPE", "N/A"),
            "eps": info.get("trailingEps", "N/A"),
            "revenue_ttm": info.get("totalRevenue", "N/A"),
            "gross_profit": info.get("grossProfits", "N/A"),
            "profit_margin": info.get("profitMargins", "N/A"),
            "return_on_equity": info.get("returnOnEquity", "N/A"),
            "return_on_assets": info.get("returnOnAssets", "N/A"),
            "debt_to_equity": info.get("debtToEquity", "N/A"),
            "current_ratio": info.get("currentRatio", "N/A"),
            "dividend_yield": info.get("dividendYield", "N/A"),
            "beta": info.get("beta", "N/A"),
            "analyst_recommendation": info.get("recommendationKey", "N/A"),
            "target_mean_price": info.get("targetMeanPrice", "N/A"),
            "recent_quarter_revenue": recent_revenue,
            "recent_quarter_net_income": recent_net_income,
            "employees": info.get("fullTimeEmployees", "N/A"),
            "business_summary": info.get("longBusinessSummary", "N/A")[:400] + "..."
            if info.get("longBusinessSummary")
            else "N/A",
        }
    except Exception as e:
        return {"error": f"Could not fetch financials for {ticker}: {str(e)}"}
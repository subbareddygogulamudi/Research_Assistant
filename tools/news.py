import requests
from datetime import datetime, timedelta

try:
    from config import get_setting
except ModuleNotFoundError:
    import os

    def get_setting(*names: str, allow_streamlit_secrets: bool = True) -> str | None:
        for name in names:
            for candidate in (name, name.upper(), name.lower()):
                value = os.getenv(candidate)
                if value:
                    return value.strip().strip("\"'")
        return None


def get_company_news(company_name: str, ticker: str = "") -> dict:
    """
    Fetches latest financial news for a company using NewsAPI.
    Falls back to yfinance news if NewsAPI key is not set.
    """
    api_key = get_setting("NEWS_API_KEY") or ""

    # --- Primary: NewsAPI ---
    if api_key:
        try:
            query = f"{company_name} stock" if not ticker else f"{company_name} OR {ticker} stock"
            from_date = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")

            url = "https://newsapi.org/v2/everything"
            params = {
                "q": query,
                "from": from_date,
                "sortBy": "relevancy",
                "language": "en",
                "pageSize": 5,
                "apiKey": api_key,
            }
            response = requests.get(url, params=params, timeout=10)
            data = response.json()

            if data.get("status") == "ok" and data.get("articles"):
                articles = []
                for article in data["articles"][:5]:
                    articles.append(
                        {
                            "title": article.get("title", ""),
                            "source": article.get("source", {}).get("name", ""),
                            "published_at": article.get("publishedAt", ""),
                            "description": article.get("description", ""),
                            "url": article.get("url", ""),
                        }
                    )
                return {
                    "company": company_name,
                    "ticker": ticker.upper() if ticker else "",
                    "news_source": "NewsAPI",
                    "articles": articles,
                }
        except Exception as e:
            pass  # Fall through to yfinance fallback

    # --- Fallback: yfinance news ---
    try:
        import yfinance as yf

        if not ticker:
            return {"error": "Ticker required for news fallback. Please provide a ticker symbol."}

        stock = yf.Ticker(ticker.upper())
        raw_news = stock.news or []
        articles = []
        for item in raw_news[:5]:
            content = item.get("content", {})
            articles.append(
                {
                    "title": content.get("title", item.get("title", "No title")),
                    "source": content.get("provider", {}).get("displayName", "Yahoo Finance"),
                    "published_at": content.get("pubDate", ""),
                    "description": content.get("summary", ""),
                    "url": content.get("canonicalUrl", {}).get("url", ""),
                }
            )
        return {
            "company": company_name,
            "ticker": ticker.upper(),
            "news_source": "Yahoo Finance (fallback)",
            "articles": articles,
        }
    except Exception as e:
        return {"error": f"Could not fetch news for {company_name}: {str(e)}"}

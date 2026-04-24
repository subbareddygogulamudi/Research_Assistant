"""
LLM Client - Connects Groq to local financial tools.
Handles the tool-calling loop:
  1. Send user message to Groq
  2. Groq decides which tools to call
  3. Execute tools locally
  4. Send results back to Groq
  5. Return final synthesized response
"""

import json
import os
import re
import sys

from groq import Groq

sys.path.insert(0, os.path.dirname(__file__))

try:
    from config import get_setting
except ModuleNotFoundError:
    try:
        from dotenv import load_dotenv
    except Exception:
        load_dotenv = None

    if load_dotenv:
        load_dotenv()

    def get_setting(*names: str, allow_streamlit_secrets: bool = True) -> str | None:
        for name in names:
            for candidate in (name, name.upper(), name.lower()):
                value = os.getenv(candidate)
                if value:
                    return value.strip().strip("\"'")

        if allow_streamlit_secrets:
            try:
                import streamlit as st

                for name in names:
                    for candidate in (name, name.upper(), name.lower()):
                        if candidate in st.secrets:
                            return str(st.secrets[candidate]).strip().strip("\"'")
            except Exception:
                pass

        return None

from tools.stock_price import get_stock_price
from tools.market_overview import get_market_overview, get_market_snapshot, resolve_market_symbol
from tools.financials import get_company_financials
from tools.news import get_company_news
from tools.ticker_search import search_ticker


def init_groq() -> Groq:
    api_key = get_setting("GROQ_API_KEY", "groq_api_key")
    if not api_key:
        raise ValueError(
            "GROQ_API_KEY is not set. For Hugging Face Spaces, add it in Settings > Variables and secrets."
        )
    return Groq(api_key=api_key)


TOOL_DECLARATIONS = [
    {
        "name": "search_ticker",
        "description": (
            "Search Yahoo Finance to resolve a company or brand name into the most likely stock ticker. "
            "Use this first when the user gives only a company name, brand name, abbreviation, or misspelled name."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "company_name": {
                    "type": "string",
                    "description": "Company or brand name e.g. 'Paytm', 'HCL Tech', 'Reliance', 'Asian Paints'",
                }
            },
            "required": ["company_name"],
        },
    },
    {
        "name": "get_stock_price",
        "description": (
            "Fetch the latest stock price and key trading metrics for a company. "
            "Use for current price, market cap, day high/low, 52-week range, volume."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "Stock ticker e.g. 'AAPL', 'TCS.NS', 'INFY.NS', 'RELIANCE.NS'",
                }
            },
            "required": ["ticker"],
        },
    },
    {
        "name": "get_market_overview",
        "description": (
            "Fetch live data for a supported market index such as NIFTY, Sensex, Bank Nifty, "
            "S&P 500, NASDAQ, or Dow Jones. Use for market-level price and overview questions."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "index_name": {
                    "type": "string",
                    "description": "Market index name e.g. 'NIFTY', 'Sensex', 'S&P 500', 'NASDAQ'",
                }
            },
            "required": ["index_name"],
        },
    },
    {
        "name": "get_market_snapshot",
        "description": (
            "Fetch a compact live snapshot of major stock market indices such as NIFTY, Sensex, "
            "S&P 500, and NASDAQ. Use for broad stock market status questions."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "get_company_financials",
        "description": (
            "Fetch fundamental financial data: P/E ratio, EPS, revenue, profit margins, "
            "ROE, debt-to-equity, analyst recommendations, target price, sector, industry."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "Stock ticker e.g. 'AAPL', 'TCS.NS', 'INFY.NS', 'RELIANCE.NS'",
                }
            },
            "required": ["ticker"],
        },
    },
    {
        "name": "get_company_news",
        "description": (
            "Fetch the latest news headlines and articles about a company. "
            "Use for recent events, announcements, and sentiment analysis."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "company_name": {
                    "type": "string",
                    "description": "Full company name e.g. 'Tata Consultancy Services', 'Infosys', 'Apple'",
                },
                "ticker": {
                    "type": "string",
                    "description": "Optional ticker for better filtering e.g. 'TCS.NS'",
                },
            },
            "required": ["company_name"],
        },
    },
]

GROQ_TOOLS = [{"type": "function", "function": tool} for tool in TOOL_DECLARATIONS]


def execute_tool(tool_name: str, tool_args: dict) -> str:
    """Execute a tool locally and return the JSON result as a string."""
    try:
        if tool_name == "search_ticker":
            result = search_ticker(tool_args["company_name"])
        elif tool_name == "get_stock_price":
            result = get_stock_price(tool_args["ticker"])
        elif tool_name == "get_market_overview":
            result = get_market_overview(tool_args["index_name"])
        elif tool_name == "get_market_snapshot":
            result = get_market_snapshot()
        elif tool_name == "get_company_financials":
            result = get_company_financials(tool_args["ticker"])
        elif tool_name == "get_company_news":
            result = get_company_news(
                company_name=tool_args["company_name"],
                ticker=tool_args.get("ticker", ""),
            )
        else:
            result = {"error": f"Unknown tool: {tool_name}"}
        return json.dumps(result, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


SYSTEM_PROMPT = """You are a professional Financial Research Assistant powered by real-time data.

Your capabilities:
- Resolve company names into stock tickers (search_ticker)
- Fetch live stock prices and trading metrics (get_stock_price)
- Fetch live market index data for NIFTY, Sensex, S&P 500, NASDAQ, and similar indices (get_market_overview)
- Fetch a compact live snapshot of major markets (get_market_snapshot)
- Retrieve fundamental financial data: P/E, EPS, revenue, margins, analyst ratings (get_company_financials)
- Get latest company news and market sentiment (get_company_news)

Guidelines:
- Only answer questions that are clearly about stocks, listed companies, market data, company financials, or market news
- Always use tools to fetch real data before answering financial questions
- If the user gives only a company or brand name, call search_ticker first to identify the ticker
- If the user asks about a market index such as NIFTY, Sensex, S&P 500, NASDAQ, or Dow Jones, use get_market_overview
- If the user asks broadly about the stock market, use get_market_snapshot
- After resolving the ticker, use the price/financial/news tools instead of guessing from memory
- For Indian stocks, use NSE tickers: TCS.NS, INFY.NS, RELIANCE.NS, WIPRO.NS, HDFCBANK.NS etc.
- For US stocks: AAPL, MSFT, GOOGL, AMZN, TSLA etc.
- Present data in a clear, structured format with sections
- Include key metrics, recent performance, and news highlights
- Add a brief analyst outlook when recommendation data is available
- Always mention the data is fetched in real-time
- Format numbers clearly (e.g., INR and USD labels)
- If a query is unclear, ask for the ticker or company name
- If the user asks about an unrelated topic such as science, programming, or machine learning, politely refuse and redirect them to stock-market-related questions

Be concise, insightful, and professional like a financial analyst report."""


TICKER_PATTERN = re.compile(r"\b[A-Z]{1,10}(?:\.[A-Z]{1,4})?\b")
PRICE_QUERY_PATTERN = re.compile(
    r"\b(current price|stock price|share price|price of|quote|stock quote)\b",
    flags=re.IGNORECASE,
)
MARKET_QUERY_PATTERN = re.compile(
    r"\b(nifty|sensex|bank nifty|s&p 500|sp500|s&p500|nasdaq|dow jones|dow|ftse 100|nikkei 225|hang seng)\b",
    flags=re.IGNORECASE,
)
FINANCIAL_QUERY_PATTERN = re.compile(
    r"\b(financials|fundamentals|pe ratio|revenue|profit|overview)\b",
    flags=re.IGNORECASE,
)
NEWS_QUERY_PATTERN = re.compile(r"\bnews\b", flags=re.IGNORECASE)
HELP_OR_META_PATTERN = re.compile(
    r"\b(why|how|not giving|not showing|wrong answer|wrong answers|issue|problem|error|bug)\b",
    flags=re.IGNORECASE,
)
GENERIC_FINANCE_TOPIC_PATTERN = re.compile(
    r"\b("
    r"stock market|share market|market|stocks|shares|investing|investment|trading|"
    r"mutual fund|mutual funds|etf|etfs|index fund|sensex|nifty|nasdaq|dow jones|"
    r"finance|financial market|capital market"
    r")\b",
    flags=re.IGNORECASE,
)
EDUCATIONAL_QUERY_PATTERN = re.compile(
    r"\b(what is|what are|explain|meaning of|define|difference between|how does)\b",
    flags=re.IGNORECASE,
)
FINANCE_DOMAIN_PATTERN = re.compile(
    r"\b("
    r"stock|stocks|share|shares|market|ticker|company|listed|listing|equity|equities|"
    r"nse|bse|nyse|nasdaq|sensex|nifty|dow|dow jones|s&p|sp500|index|indices|"
    r"price|quote|financials|fundamentals|revenue|profit|margin|earnings|pe|p/e|eps|"
    r"dividend|volume|market cap|analyst|buy|sell|hold|news|ipo|exchange|portfolio"
    r")\b",
    flags=re.IGNORECASE,
)

OUT_OF_SCOPE_RESPONSE = (
    "I can only help with stock-market-related queries using live data. "
    "Please ask about a listed company, ticker symbol, stock price, financials, or market news."
)


def extract_explicit_ticker(user_message: str) -> str | None:
    """
    Extract an explicit ticker from the user message.
    Examples: AAPL, MSFT, INFY.NS, HCLTECH.NS
    """
    matches = TICKER_PATTERN.findall(user_message)
    if not matches:
        return None

    ignored_words = {
        "WHAT",
        "PRICE",
        "STOCK",
        "ABOUT",
        "NEWS",
        "SHOW",
        "COMPARE",
        "FOR",
        "WITH",
        "THE",
        "AND",
        "BUY",
        "IS",
    }

    for match in matches:
        candidate = match.upper()
        if candidate not in ignored_words:
            return candidate
    return None


def extract_company_query(user_message: str) -> str:
    """
    Remove common finance keywords so we can search for the company name.
    Example:
    'zomato stock price today' -> 'zomato'
    """
    cleaned_message = re.sub(r"'s\b", "", user_message, flags=re.IGNORECASE)
    cleaned = re.sub(
        r"\b("
        r"what|is|the|current|latest|stock|share|price|today|about|quote|show|me|for|"
        r"news|financials|fundamentals|overview|summarize|summarise|summary|performance|"
        r"details|data|analysis|analyze|analyse|on"
        r")\b",
        " ",
        cleaned_message,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ?.,")
    return cleaned


def resolve_symbol_and_name(user_message: str) -> tuple[str | None, str | None]:
    """
    Resolve either an explicit ticker or a company-name query into a ticker.
    Returns (ticker, display_name).
    """
    ticker = extract_explicit_ticker(user_message)
    if ticker:
        return ticker, None

    company_query = extract_company_query(user_message)
    if not company_query:
        return None, None

    search_result = search_ticker(company_query)
    best_match = search_result.get("best_match") or {}
    return (
        best_match.get("symbol"),
        best_match.get("long_name") or best_match.get("short_name") or company_query,
    )


def build_resolution_help(user_message: str) -> str | None:
    """
    Return a helpful message when we cannot map a company name to a ticker.
    """
    company_query = extract_company_query(user_message)
    if not company_query:
        return None

    search_result = search_ticker(company_query)
    matches = search_result.get("matches") or []
    if not matches:
        return (
            f"I could not confidently resolve '{company_query}' to a stock ticker. "
            "Please try the exact ticker symbol, for example `INFY.NS` or `AAPL`."
        )

    suggestions = ", ".join(match.get("symbol", "") for match in matches[:3] if match.get("symbol"))
    if suggestions:
        return (
            f"I could not confidently complete that request for '{company_query}'. "
            f"Try one of these ticker symbols: {suggestions}."
        )
    return None


def extract_compare_targets(user_message: str) -> tuple[str, str] | None:
    """
    Extract comparison targets from prompts like:
    'compare apple and microsoft financials'
    """
    match = re.search(r"compare\s+(.+?)\s+and\s+(.+)", user_message, flags=re.IGNORECASE)
    if not match:
        return None

    left = re.sub(
        r"\b(financials|fundamentals|stock|price|overview|today|news)\b",
        " ",
        match.group(1),
        flags=re.IGNORECASE,
    )
    right = re.sub(
        r"\b(financials|fundamentals|stock|price|overview|today|news)\b",
        " ",
        match.group(2),
        flags=re.IGNORECASE,
    )

    left = re.sub(r"\s+", " ", left).strip(" ?.,")
    right = re.sub(r"\s+", " ", right).strip(" ?.,")
    if not left or not right:
        return None
    return left, right


def is_finance_related(user_message: str) -> bool:
    if extract_explicit_ticker(user_message):
        return True

    if FINANCE_DOMAIN_PATTERN.search(user_message):
        return True

    company_query = extract_company_query(user_message)
    if company_query and len(company_query.split()) <= 4 and not EDUCATIONAL_QUERY_PATTERN.search(user_message):
        return True

    return False


def try_direct_response(user_message: str) -> str | None:
    """
    Handle simple stock requests without calling Groq.
    This reduces latency and avoids unnecessary LLM usage.
    """
    lowered = user_message.lower()

    # Do not force a stock lookup for meta/debug questions about the app itself.
    if HELP_OR_META_PATTERN.search(user_message):
        return None

    if not is_finance_related(user_message):
        return OUT_OF_SCOPE_RESPONSE

    if (
        "stock market" in lowered
        or "share market" in lowered
        or ("market" in lowered and EDUCATIONAL_QUERY_PATTERN.search(user_message))
    ):
        snapshot = get_market_snapshot()
        if snapshot.get("error"):
            return snapshot["error"]

        lines = ["Here is a live stock market snapshot:", ""]
        for market in snapshot.get("markets", []):
            lines.append(
                f"- {market.get('index_name', 'Unknown')} ({market.get('symbol', 'N/A')}): "
                f"{market.get('current_price', 'N/A')} {market.get('currency', '')} | "
                f"Open {market.get('open', 'N/A')} | "
                f"Day High {market.get('day_high', 'N/A')} | "
                f"Day Low {market.get('day_low', 'N/A')}"
            )
        lines.append("")
        lines.append("This data was fetched in real time.")
        return "\n".join(lines)

    market_symbol, _ = resolve_market_symbol(user_message)
    if market_symbol:
        result = get_market_overview(user_message)
        if result.get("error"):
            return result["error"]

        return (
            f"Here is the latest market data for {result.get('index_name', user_message)} ({result.get('symbol', market_symbol)}):\n\n"
            f"- Current Price: {result.get('current_price', 'N/A')} {result.get('currency', '')}\n"
            f"- Previous Close: {result.get('previous_close', 'N/A')}\n"
            f"- Open: {result.get('open', 'N/A')}\n"
            f"- Day High: {result.get('day_high', 'N/A')}\n"
            f"- Day Low: {result.get('day_low', 'N/A')}\n"
            f"- 52 Week High: {result.get('52_week_high', 'N/A')}\n"
            f"- 52 Week Low: {result.get('52_week_low', 'N/A')}\n"
            f"- Exchange: {result.get('exchange', 'N/A')}\n\n"
            "This data was fetched in real time."
        )

    # Educational but finance-domain queries that are not backed by a live-data tool should be redirected.
    if EDUCATIONAL_QUERY_PATTERN.search(user_message) and GENERIC_FINANCE_TOPIC_PATTERN.search(user_message):
        snapshot = get_market_snapshot()
        if snapshot.get("error"):
            return (
                "I focus on live stock-market data. "
                "Please ask about a supported market index or listed company, for example `NIFTY latest price`, "
                "`Sensex overview`, or `latest news on Reliance`."
            )

        lines = ["Here is a live stock market snapshot:", ""]
        for market in snapshot.get("markets", []):
            lines.append(
                f"- {market.get('index_name', 'Unknown')} ({market.get('symbol', 'N/A')}): "
                f"{market.get('current_price', 'N/A')} {market.get('currency', '')}"
            )
        lines.append("")
        lines.append("Ask for a specific index or company if you want more detailed live data.")
        return "\n".join(lines)

    compare_targets = extract_compare_targets(user_message)
    if compare_targets and any(
        keyword in lowered for keyword in ["financials", "fundamentals", "compare", "overview"]
    ):
        left_symbol, left_name = resolve_symbol_and_name(compare_targets[0])
        right_symbol, right_name = resolve_symbol_and_name(compare_targets[1])
        if left_symbol and right_symbol:
            left = get_company_financials(left_symbol)
            right = get_company_financials(right_symbol)
            if not left.get("error") and not right.get("error"):
                return (
                    f"Here is a direct financial comparison:\n\n"
                    f"- {left.get('company_name', left_name or left_symbol)} ({left.get('ticker', left_symbol)}): "
                    f"P/E {left.get('pe_ratio', 'N/A')}, EPS {left.get('eps', 'N/A')}, "
                    f"Revenue {left.get('revenue_ttm', 'N/A')}, Profit Margin {left.get('profit_margin', 'N/A')}, "
                    f"ROE {left.get('return_on_equity', 'N/A')}\n"
                    f"- {right.get('company_name', right_name or right_symbol)} ({right.get('ticker', right_symbol)}): "
                    f"P/E {right.get('pe_ratio', 'N/A')}, EPS {right.get('eps', 'N/A')}, "
                    f"Revenue {right.get('revenue_ttm', 'N/A')}, Profit Margin {right.get('profit_margin', 'N/A')}, "
                    f"ROE {right.get('return_on_equity', 'N/A')}\n\n"
                    "This data was fetched in real time."
                )

    ticker, resolved_name = resolve_symbol_and_name(user_message)
    if not ticker:
        return build_resolution_help(user_message)

    if PRICE_QUERY_PATTERN.search(user_message):
        result = get_stock_price(ticker)
        if result.get("error"):
            return result["error"]

        currency = result.get("currency", "")
        return (
            f"Here is the latest stock data for {result.get('company_name', resolved_name or ticker)} ({result.get('ticker', ticker)}):\n\n"
            f"- Current Price: {result.get('current_price', 'N/A')} {currency}\n"
            f"- Previous Close: {result.get('previous_close', 'N/A')}\n"
            f"- Open: {result.get('open', 'N/A')}\n"
            f"- Day High: {result.get('day_high', 'N/A')}\n"
            f"- Day Low: {result.get('day_low', 'N/A')}\n"
            f"- 52 Week High: {result.get('52_week_high', 'N/A')}\n"
            f"- 52 Week Low: {result.get('52_week_low', 'N/A')}\n"
            f"- Volume: {result.get('volume', 'N/A')}\n"
            f"- Exchange: {result.get('exchange', 'N/A')}\n\n"
            "This data was fetched in real time."
        )

    # If the prompt is just a company/ticker name, default to live stock data.
    simple_query = extract_company_query(user_message)
    if (
        simple_query
        and len(simple_query.split()) <= 5
        and not HELP_OR_META_PATTERN.search(simple_query)
        and not GENERIC_FINANCE_TOPIC_PATTERN.search(simple_query)
        and not EDUCATIONAL_QUERY_PATTERN.search(user_message)
    ):
        result = get_stock_price(ticker)
        if result.get("error"):
            return result["error"]

        currency = result.get("currency", "")
        return (
            f"Here is the latest stock data for {result.get('company_name', resolved_name or ticker)} ({result.get('ticker', ticker)}):\n\n"
            f"- Current Price: {result.get('current_price', 'N/A')} {currency}\n"
            f"- Previous Close: {result.get('previous_close', 'N/A')}\n"
            f"- Open: {result.get('open', 'N/A')}\n"
            f"- Day High: {result.get('day_high', 'N/A')}\n"
            f"- Day Low: {result.get('day_low', 'N/A')}\n"
            f"- 52 Week High: {result.get('52_week_high', 'N/A')}\n"
            f"- 52 Week Low: {result.get('52_week_low', 'N/A')}\n"
            f"- Volume: {result.get('volume', 'N/A')}\n"
            f"- Exchange: {result.get('exchange', 'N/A')}\n\n"
            "This data was fetched in real time."
        )

    if FINANCIAL_QUERY_PATTERN.search(user_message):
        result = get_company_financials(ticker)
        if result.get("error"):
            return None

        return (
            f"Here is the financial overview for {result.get('company_name', resolved_name or ticker)} ({result.get('ticker', ticker)}):\n\n"
            f"- Sector: {result.get('sector', 'N/A')}\n"
            f"- Industry: {result.get('industry', 'N/A')}\n"
            f"- P/E Ratio: {result.get('pe_ratio', 'N/A')}\n"
            f"- Forward P/E: {result.get('forward_pe', 'N/A')}\n"
            f"- EPS: {result.get('eps', 'N/A')}\n"
            f"- Revenue (TTM): {result.get('revenue_ttm', 'N/A')}\n"
            f"- Profit Margin: {result.get('profit_margin', 'N/A')}\n"
            f"- ROE: {result.get('return_on_equity', 'N/A')}\n"
            f"- Debt to Equity: {result.get('debt_to_equity', 'N/A')}\n"
            f"- Analyst Recommendation: {result.get('analyst_recommendation', 'N/A')}\n"
            f"- Target Mean Price: {result.get('target_mean_price', 'N/A')}\n\n"
            "This data was fetched in real time."
        )

    if NEWS_QUERY_PATTERN.search(user_message):
        result = get_company_news(resolved_name or ticker, ticker)
        if result.get("error"):
            return None

        articles = result.get("articles", [])[:3]
        if not articles:
            return None

        lines = [
            f"Here are the latest news highlights for {result.get('company', resolved_name or ticker)} ({result.get('ticker', ticker)}):",
            "",
        ]
        for article in articles:
            lines.append(
                f"- {article.get('title', 'No title')} | {article.get('source', 'Unknown source')} | {article.get('published_at', 'N/A')}"
            )
        lines.append("")
        lines.append(f"News source: {result.get('news_source', 'N/A')}")
        return "\n".join(lines)

    return None


def normalize_history(conversation_history: list) -> list:
    """
    Convert or reset old history formats so the app can switch providers cleanly.
    """
    if not conversation_history:
        return []

    normalized = []
    for message in conversation_history:
        if not isinstance(message, dict):
            return []

        if "content" in message and "role" in message:
            normalized.append(message)
            continue

        # Old Gemini history format - best effort conversion for plain text messages only.
        role = message.get("role")
        parts = message.get("parts")
        if role and isinstance(parts, list):
            text_chunks = [part.get("text") for part in parts if isinstance(part, dict) and part.get("text")]
            if text_chunks:
                normalized.append(
                    {
                        "role": "assistant" if role == "model" else role,
                        "content": "".join(text_chunks),
                    }
                )
                continue

        return []

    return normalized


def chat(user_message: str, conversation_history: list) -> tuple[str, list]:
    """
    Send a message to Groq and handle the tool-calling loop.

    Args:
        user_message: The user's input
        conversation_history: List of previous messages (OpenAI-style format)

    Returns:
        (assistant_response_text, updated_conversation_history)
    """
    conversation_history = normalize_history(conversation_history)

    direct_response = try_direct_response(user_message)
    if direct_response:
        conversation_history.append({"role": "user", "content": user_message})
        conversation_history.append({"role": "assistant", "content": direct_response})
        return direct_response, conversation_history

    client = init_groq()
    conversation_history.append({"role": "user", "content": user_message})

    model_name = get_setting("GROQ_MODEL", allow_streamlit_secrets=True) or "openai/gpt-oss-120b"

    max_iterations = 2

    for _ in range(max_iterations):
        messages = [{"role": "system", "content": SYSTEM_PROMPT}, *conversation_history]
        response = client.chat.completions.create(
            model=model_name,
            messages=messages,
            tools=GROQ_TOOLS,
            tool_choice="auto",
            temperature=0.2,
        )

        message = response.choices[0].message
        tool_calls = message.tool_calls or []

        if not tool_calls:
            final_text = message.content or "I could not generate a response."
            conversation_history.append({"role": "assistant", "content": final_text})
            return final_text, conversation_history

        conversation_history.append(
            {
                "role": "assistant",
                "content": message.content,
                "tool_calls": [
                    {
                        "id": tool_call.id,
                        "type": "function",
                        "function": {
                            "name": tool_call.function.name,
                            "arguments": tool_call.function.arguments,
                        },
                    }
                    for tool_call in tool_calls
                ],
            }
        )

        for tool_call in tool_calls:
            try:
                tool_args = json.loads(tool_call.function.arguments or "{}")
            except json.JSONDecodeError:
                tool_args = {}

            tool_result = execute_tool(tool_call.function.name, tool_args)
            conversation_history.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": tool_call.function.name,
                    "content": tool_result,
                }
            )

    return "I encountered an issue processing your request. Please try again.", conversation_history

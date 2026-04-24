"""
MCP Server for Financial Research Assistant
Exposes financial tools for stock prices, market indices, company financials, news, and ticker search
Run standalone with: python mcp_server.py
"""

import json
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

from tools.stock_price import get_stock_price
from tools.market_overview import get_market_overview
from tools.financials import get_company_financials
from tools.news import get_company_news
from tools.ticker_search import search_ticker

app = Server("financial-research-server")


# ── Tool Definitions ──────────────────────────────────────────────────────────

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="search_ticker",
            description=(
                "Searches Yahoo Finance to resolve a company name or brand name into the most likely "
                "stock ticker. Use this when the user does not provide an exact ticker."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "company_name": {
                        "type": "string",
                        "description": "Company or brand name, e.g. 'Paytm', 'HCL Tech', 'Apple'",
                    }
                },
                "required": ["company_name"],
            },
        ),
        types.Tool(
            name="get_stock_price",
            description=(
                "Fetches the latest stock price and trading metrics for a company. "
                "Use this when the user asks about current price, market cap, 52-week high/low, "
                "volume, or any real-time trading data."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "ticker": {
                        "type": "string",
                        "description": "Stock ticker symbol, e.g. 'AAPL', 'TCS.NS', 'INFY.NS'",
                    }
                },
                "required": ["ticker"],
            },
        ),
        types.Tool(
            name="get_market_overview",
            description=(
                "Fetches live data for a supported market index such as NIFTY, Sensex, Bank Nifty, "
                "S&P 500, NASDAQ, or Dow Jones."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "index_name": {
                        "type": "string",
                        "description": "Market index name, e.g. 'NIFTY', 'Sensex', 'S&P 500', 'NASDAQ'",
                    }
                },
                "required": ["index_name"],
            },
        ),
        types.Tool(
            name="get_company_financials",
            description=(
                "Fetches fundamental financial data for a company including P/E ratio, EPS, "
                "revenue, profit margins, ROE, debt-to-equity, analyst recommendations, and more. "
                "Use this when the user asks about financial health, valuation, or performance."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "ticker": {
                        "type": "string",
                        "description": "Stock ticker symbol, e.g. 'AAPL', 'TCS.NS', 'INFY.NS'",
                    }
                },
                "required": ["ticker"],
            },
        ),
        types.Tool(
            name="get_company_news",
            description=(
                "Fetches the latest news headlines and articles about a company. "
                "Use this when the user asks about recent developments, news, or events "
                "surrounding a company."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "company_name": {
                        "type": "string",
                        "description": "Full company name, e.g. 'Tata Consultancy Services', 'Apple'",
                    },
                    "ticker": {
                        "type": "string",
                        "description": "Optional ticker symbol for better news filtering, e.g. 'TCS.NS'",
                    },
                },
                "required": ["company_name"],
            },
        ),
    ]


# ── Tool Execution ─────────────────────────────────────────────────────────────

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    try:
        if name == "search_ticker":
            result = search_ticker(arguments["company_name"])

        elif name == "get_stock_price":
            result = get_stock_price(arguments["ticker"])

        elif name == "get_market_overview":
            result = get_market_overview(arguments["index_name"])

        elif name == "get_company_financials":
            result = get_company_financials(arguments["ticker"])

        elif name == "get_company_news":
            result = get_company_news(
                company_name=arguments["company_name"],
                ticker=arguments.get("ticker", ""),
            )
        else:
            result = {"error": f"Unknown tool: {name}"}

        return [types.TextContent(type="text", text=json.dumps(result, indent=2))]

    except Exception as e:
        return [types.TextContent(type="text", text=json.dumps({"error": str(e)}))]


# ── Entry Point ────────────────────────────────────────────────────────────────

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())

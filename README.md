# Financial Research Assistant

A Streamlit-based financial chatbot that provides real-time stock prices, company fundamentals, ticker search, and recent news.

## Features

- Real-time stock price lookup
- Company financial overview
- Latest company news
- Company name to ticker resolution
- Direct tool-based replies for simple queries
- Groq-powered analysis for complex questions
- Deployable on local Streamlit and Hugging Face Spaces

## Tech Stack

- Python
- Streamlit
- Groq
- yfinance
- requests
- python-dotenv
- MCP

## Project Structure

```text
financial_chatbot/
|-- app.py
|-- llm_client.py
|-- mcp_server.py
|-- config.py
|-- requirements.txt
|-- tools/
|   |-- stock_price.py
|   |-- financials.py
|   |-- news.py
|   |-- ticker_search.py
```

## How It Works

1. The user asks a finance question in the Streamlit chat app.
2. Simple requests like stock price or financial overview are answered directly from tools.
3. More complex questions go through Groq with tool calling.
4. Data is fetched from Yahoo Finance and optionally NewsAPI.

## Setup

Install dependencies:

```bash
pip install -r requirements.txt
```

Add environment variables:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
NEWS_API_KEY=your_newsapi_key_optional
```

Run the app:

```bash
streamlit run app.py
```

## Hugging Face Spaces

- Use `Streamlit` as the Space SDK
- Add `GROQ_API_KEY` in `Settings > Variables and secrets`
- `NEWS_API_KEY` is optional

## Example Queries

- `What is the current price of INFY.NS?`
- `Show me HDFCBANK.NS financials`
- `Latest news on Reliance Industries`
- `Compare Apple and Microsoft financials`
- `Paytm stock price`

## Notes

- `GROQ_API_KEY` is required for LLM-based responses
- If `NEWS_API_KEY` is not provided, the app falls back to Yahoo Finance news
- Yahoo Finance data may sometimes be incomplete depending on the ticker

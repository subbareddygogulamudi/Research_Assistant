import yfinance as yf
import re
from difflib import get_close_matches

ALIASES = {
    "policybazaar": {
        "symbol": "PBFINTECH.NS",
        "short_name": "Policybazaar",
        "long_name": "PB Fintech Limited",
        "exchange": "NSE",
        "quote_type": "EQUITY",
    },
    "policybazar": {
        "symbol": "PBFINTECH.NS",
        "short_name": "Policybazaar",
        "long_name": "PB Fintech Limited",
        "exchange": "NSE",
        "quote_type": "EQUITY",
    },
    "paytm": {
        "symbol": "PAYTM.NS",
        "short_name": "Paytm",
        "long_name": "One 97 Communications Limited",
        "exchange": "NSE",
        "quote_type": "EQUITY",
    },
    "zomato": {
        "symbol": "ETERNAL.NS",
        "short_name": "Zomato",
        "long_name": "Eternal Limited",
        "exchange": "NSE",
        "quote_type": "EQUITY",
    },
    "swiggy": {
        "symbol": "SWIGGY.NS",
        "short_name": "Swiggy",
        "long_name": "Swiggy Limited",
        "exchange": "NSE",
        "quote_type": "EQUITY",
    },
    "mrf": {
        "symbol": "MRF.NS",
        "short_name": "MRF",
        "long_name": "MRF Limited",
        "exchange": "NSE",
        "quote_type": "EQUITY",
    },
    "irfc": {
        "symbol": "IRFC.NS",
        "short_name": "IRFC",
        "long_name": "Indian Railway Finance Corporation Limited",
        "exchange": "NSE",
        "quote_type": "EQUITY",
    },
    "wipro": {
        "symbol": "WIPRO.NS",
        "short_name": "Wipro",
        "long_name": "Wipro Limited",
        "exchange": "NSE",
        "quote_type": "EQUITY",
    },
    "unionbankofindia": {
        "symbol": "UNIONBANK.NS",
        "short_name": "Union Bank",
        "long_name": "Union Bank of India",
        "exchange": "NSE",
        "quote_type": "EQUITY",
    },
    "unionbankindia": {
        "symbol": "UNIONBANK.NS",
        "short_name": "Union Bank",
        "long_name": "Union Bank of India",
        "exchange": "NSE",
        "quote_type": "EQUITY",
    },
    "rolexrings": {
        "symbol": "ROLEXRINGS.NS",
        "short_name": "Rolex Rings",
        "long_name": "Rolex Rings Limited",
        "exchange": "NSE",
        "quote_type": "EQUITY",
    },
    "amararajaenergy": {
        "symbol": "ARE&M.NS",
        "short_name": "Amara Raja Energy",
        "long_name": "Amara Raja Energy & Mobility Limited",
        "exchange": "NSE",
        "quote_type": "EQUITY",
    },
    "amararajaenergymobility": {
        "symbol": "ARE&M.NS",
        "short_name": "Amara Raja Energy",
        "long_name": "Amara Raja Energy & Mobility Limited",
        "exchange": "NSE",
        "quote_type": "EQUITY",
    },
    "amararajabatteries": {
        "symbol": "ARE&M.NS",
        "short_name": "Amara Raja Energy",
        "long_name": "Amara Raja Energy & Mobility Limited",
        "exchange": "NSE",
        "quote_type": "EQUITY",
    },
}


def _normalize_alias_key(value: str) -> str:
    return "".join(ch for ch in value.strip().lower() if ch.isalnum())


def _collapse_company_name(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip())


def _tokenize(value: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9]+", value.lower())
        if len(token) > 1
        and token
        not in {
            "inc",
            "ltd",
            "llc",
            "labs",
            "lab",
            "corp",
            "plc",
            "co",
            "company",
            "limited",
            "corporation",
            "holdings",
            "group",
            "research",
        }
    }


def _score_match(company_name: str, quote: dict) -> int:
    """
    Rank Yahoo Finance search results so common equity symbols are preferred.
    This avoids cases like IRFC mapping to unrelated futures/contracts.
    """
    query = company_name.strip().lower()
    symbol = (quote.get("symbol") or "").upper()
    short_name = (quote.get("shortname") or "").lower()
    long_name = (quote.get("longname") or "").lower()
    exchange = (quote.get("exchDisp") or quote.get("exchange") or "").lower()
    quote_type = (quote.get("quoteType") or "").upper()
    query_tokens = _tokenize(company_name)
    name_tokens = _tokenize(f"{short_name} {long_name}")
    overlap = len(query_tokens & name_tokens)
    normalized_query = _normalize_alias_key(company_name)
    normalized_short = _normalize_alias_key(short_name)
    normalized_long = _normalize_alias_key(long_name)

    score = 0

    if quote_type == "EQUITY":
        score += 50
    elif quote_type in {"ETF", "MUTUALFUND"}:
        score += 10
    else:
        score -= 20

    if symbol.endswith(".NS"):
        score += 40
    elif symbol.endswith(".BO"):
        score += 25

    if "nse" in exchange or "india" in exchange:
        score += 20
    elif "bse" in exchange:
        score += 10

    if query == symbol.lower():
        score += 60
    elif query in symbol.lower():
        score += 30

    if query == short_name or query == long_name:
        score += 50
    elif query in short_name or query in long_name:
        score += 25

    if normalized_query and (
        normalized_query == normalized_short
        or normalized_query == normalized_long
        or normalized_query in normalized_short
        or normalized_query in normalized_long
    ):
        score += 60

    if overlap:
        score += overlap * 20
    elif query_tokens:
        score -= 80

    # Multi-word company names should not resolve on a single generic word overlap.
    if len(query_tokens) >= 2 and overlap < 2 and normalized_query not in normalized_short and normalized_query not in normalized_long:
        score -= 120

    if "=" in symbol or quote_type in {"FUTURE", "INDEX", "CURRENCY"}:
        score -= 50

    return score


def search_ticker(company_name: str) -> dict:
    """
    Search Yahoo Finance for the most likely ticker for a company name.
    Returns the best match plus a few alternatives to help the LLM choose.
    """
    try:
        company_name = _collapse_company_name(company_name)
        normalized = _normalize_alias_key(company_name)
        if normalized in ALIASES:
            alias_match = ALIASES[normalized]
            return {
                "query": company_name,
                "best_match": alias_match,
                "matches": [alias_match],
            }

        close_aliases = get_close_matches(normalized, ALIASES.keys(), n=1, cutoff=0.84)
        if close_aliases:
            alias_match = ALIASES[close_aliases[0]]
            return {
                "query": company_name,
                "best_match": alias_match,
                "matches": [alias_match],
            }

        search = yf.Search(
            query=company_name,
            max_results=8,
            news_count=0,
            enable_fuzzy_query=True,
        )

        quotes = search.quotes or []
        if not quotes:
            return {
                "query": company_name,
                "best_match": None,
                "matches": [],
                "error": f"No ticker match found for '{company_name}'.",
            }

        filtered_matches = []
        for quote in quotes:
            symbol = quote.get("symbol")
            if not symbol:
                continue

            filtered_matches.append(
                {
                    "symbol": symbol.upper(),
                    "short_name": quote.get("shortname", ""),
                    "long_name": quote.get("longname", ""),
                    "exchange": quote.get("exchDisp", quote.get("exchange", "")),
                    "quote_type": quote.get("quoteType", ""),
                    "score": _score_match(company_name, quote),
                }
            )

        if not filtered_matches:
            return {
                "query": company_name,
                "best_match": None,
                "matches": [],
                "error": f"No usable ticker match found for '{company_name}'.",
            }

        filtered_matches.sort(key=lambda match: match.get("score", 0), reverse=True)

        best_score = filtered_matches[0].get("score", 0)
        if best_score < 80:
            return {
                "query": company_name,
                "best_match": None,
                "matches": [{k: v for k, v in match.items() if k != "score"} for match in filtered_matches[:5]],
                "error": f"No confident ticker match found for '{company_name}'.",
            }

        return {
            "query": company_name,
            "best_match": {k: v for k, v in filtered_matches[0].items() if k != "score"},
            "matches": [{k: v for k, v in match.items() if k != "score"} for match in filtered_matches[:5]],
        }
    except Exception as e:
        return {"error": f"Could not search ticker for {company_name}: {str(e)}"}

import os

try:
    from dotenv import load_dotenv
except Exception:
    load_dotenv = None


def load_environment() -> None:
    """Load local .env values when available without requiring them in production."""
    if load_dotenv:
        load_dotenv()


def _clean_secret(value: str | None) -> str | None:
    if value is None:
        return None

    cleaned = value.strip().strip("\"'")
    return cleaned or None


def get_setting(*names: str, allow_streamlit_secrets: bool = True) -> str | None:
    """
    Read a setting from environment variables and optionally Streamlit secrets.
    The first non-empty match wins, and aliases are mirrored back into os.environ.
    """
    candidates = []
    for name in names:
        candidates.extend({name, name.upper(), name.lower()})

    for candidate in candidates:
        value = _clean_secret(os.getenv(candidate))
        if value:
            for alias in candidates:
                os.environ.setdefault(alias, value)
            return value

    if allow_streamlit_secrets:
        try:
            import streamlit as st

            for candidate in candidates:
                if candidate in st.secrets:
                    value = _clean_secret(str(st.secrets[candidate]))
                    if value:
                        for alias in candidates:
                            os.environ.setdefault(alias, value)
                        return value
        except Exception:
            pass

    return None


load_environment()

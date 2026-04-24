"""
Financial Research Assistant - Streamlit App
Deploy on Hugging Face Spaces (SDK: streamlit)
"""

import streamlit as st

try:
    from config import get_setting
except ModuleNotFoundError:
    import os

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
                for name in names:
                    for candidate in (name, name.upper(), name.lower()):
                        if candidate in st.secrets:
                            return str(st.secrets[candidate]).strip().strip("\"'")
            except Exception:
                pass

        return None


st.set_page_config(
    page_title="Financial Research Assistant",
    page_icon="Financial",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .main-header {
        background: linear-gradient(135deg, #0f2027, #203a43, #2c5364);
        padding: 2rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        text-align: center;
        color: white;
    }

    .main-header h1 {
        font-size: 2rem;
        font-weight: 700;
        margin: 0;
    }

    .main-header p {
        font-size: 0.95rem;
        opacity: 0.8;
        margin: 0.4rem 0 0 0;
    }

    .stChatMessage {
        border-radius: 12px;
    }

    footer {
        visibility: hidden;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="main-header">
        <h1>Financial Research Assistant</h1>
        <p>Real-time stock data and fundamentals powered by Groq</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    if st.button("Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.history = []
        st.rerun()

    st.caption("Built with Streamlit, Groq, yfinance, and optional NewsAPI")


if "messages" not in st.session_state:
    st.session_state.messages = []

if "history" not in st.session_state:
    st.session_state.history = []


if not st.session_state.messages:
    st.markdown("#### Try asking")
    suggestions = [
        "Summarize TCS's financial performance",
        "What is the current price of INFY.NS?",
        "NIFTY latest price",
        "S&P 500 overview",
        "Compare Apple and Microsoft financials",
        "Latest news on Reliance Industries",
        "Show me NVDA stock overview",
    ]
    cols = st.columns(3)
    for index, suggestion in enumerate(suggestions):
        with cols[index % 3]:
            if st.button(suggestion, key=f"suggestion_{index}", use_container_width=True):
                st.session_state.pending_input = suggestion
                st.rerun()

    st.divider()


for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


if "pending_input" in st.session_state:
    prompt = st.session_state.pop("pending_input")
else:
    prompt = st.chat_input("Ask about any stock, company financials, or market news...")


if prompt:
    groq_api_key = get_setting("GROQ_API_KEY", "groq_api_key")
    if not groq_api_key:
        st.error(
            "Please set `GROQ_API_KEY` before using the app. "
            "On Hugging Face Spaces, add it in Settings > Variables and secrets. "
            "For local Streamlit, keep it in `.env`."
        )
        st.stop()

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Fetching real-time data and analyzing..."):
            try:
                from llm_client import chat

                response_text, updated_history = chat(
                    user_message=prompt,
                    conversation_history=st.session_state.history.copy(),
                )
                st.session_state.history = updated_history
                st.markdown(response_text)
                st.session_state.messages.append({"role": "assistant", "content": response_text})
            except ValueError as exc:
                st.error(f"Configuration error: {exc}")
            except Exception as exc:
                error_text = str(exc)
                if "API_KEY" in error_text.upper() or "api key" in error_text.lower():
                    st.error(
                        "Invalid Groq API key. "
                        "If this is deployed on Hugging Face Spaces, update `GROQ_API_KEY` in Settings > Variables and secrets."
                    )
                elif "quota" in error_text.lower() or "429" in error_text:
                    st.error(
                        "Rate limit reached from the Groq API. Wait a moment and try again, or use a plan with higher limits."
                    )
                else:
                    st.error(f"An error occurred: {error_text}")

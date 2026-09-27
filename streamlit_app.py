"""Streamlit frontend for the LiveKit browser voice client."""
from __future__ import annotations

import os
from urllib.parse import urlsplit

import streamlit as st
from dotenv import load_dotenv


load_dotenv()


def _voice_client_url(value: str) -> str:
    url = urlsplit(value.strip())
    if url.scheme not in {"http", "https"} or not url.netloc or url.username or url.password:
        raise ValueError("VOICE_WEB_CLIENT_URL must be an absolute HTTP or HTTPS URL without credentials.")
    if url.scheme == "http" and url.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("Use HTTPS for a remote voice client; HTTP is allowed only on localhost.")
    return value.strip()


def main() -> None:
    st.set_page_config(
        page_title="Nova Telecom Voice Support",
        page_icon="🎧",
        layout="centered",
    )
    st.title("Nova Telecom Voice Support")
    st.caption("Ask about mobile plans, coverage, roaming, billing, or account support.")
    st.markdown(
        "Use the embedded LiveKit client to start a real-time voice conversation. "
        "The agent can listen, respond with speech, and be interrupted while speaking."
    )

    try:
        client_url = _voice_client_url(
            os.getenv("VOICE_WEB_CLIENT_URL", "http://localhost:8000/")
        )
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

    st.link_button("Open voice client in a new tab", client_url)
    st.components.v1.iframe(client_url, height=690, scrolling=True)

    with st.expander("Before you start"):
        st.markdown(
            "- Allow microphone access when your browser prompts you.\n"
            "- Microphone access requires HTTPS or `localhost`.\n"
            "- This demonstration uses mock customer data; do not enter payment details, "
            "CVV, UPI PIN, or OTP.\n"
            "- The voice client and LiveKit agent must be running."
        )


if __name__ == "__main__":
    main()

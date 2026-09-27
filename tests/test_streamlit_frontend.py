import pytest

from streamlit_app import _voice_client_url


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost:8000/",
        "https://voice.example.com/",
    ],
)
def test_voice_client_url_accepts_http_urls(url):
    assert _voice_client_url(url) == url


@pytest.mark.parametrize(
    "url",
    [
        "",
        "localhost:8000",
        "ftp://voice.example.com/",
        "http://voice.example.com/",
        "https://user:password@voice.example.com/",
    ],
)
def test_voice_client_url_rejects_invalid_or_credentialed_urls(url):
    with pytest.raises(ValueError):
        _voice_client_url(url)

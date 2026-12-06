import pytest

from app.chat import messages
from app.filings import corpus


@pytest.fixture(autouse=True)
def restore(monkeypatch):
    # load() changes the dicts in place; give it copies so other tests see the defaults.
    monkeypatch.setattr(corpus, "COMPANY_NAMES", dict(corpus.COMPANY_NAMES))
    monkeypatch.setattr(corpus, "YEARS", dict(corpus.YEARS))


def test_defaults_are_the_original_corpus():
    assert corpus.tickers() == ["AAPL", "AMZN", "GOOGL", "MSFT", "NVDA"]
    assert (corpus.first_year(), corpus.last_year()) == (2021, 2025)
    assert messages.COMPANY_NAMES["NVDA"] == "NVIDIA"


def test_load_reads_tickers_years_and_new_names():
    corpus.load([("AAPL", None, 2024), ("AAPL", None, 2023), ("TSLA", "Tesla, Inc.", 2019)])
    assert corpus.YEARS == {"AAPL": [2023, 2024], "TSLA": [2019]}
    assert corpus.COMPANY_NAMES["TSLA"] == "Tesla, Inc."
    assert (corpus.first_year(), corpus.last_year()) == (2019, 2024)


def test_the_original_short_names_win_over_edgar_names():
    corpus.load([("AAPL", "Apple Inc.", 2024)])
    assert corpus.COMPANY_NAMES["AAPL"] == "Apple"


def test_an_empty_table_keeps_the_defaults():
    corpus.load([])
    assert corpus.tickers() == ["AAPL", "AMZN", "GOOGL", "MSFT", "NVDA"]

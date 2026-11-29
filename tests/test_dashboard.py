"""Every dashboard page runs without errors, including after changing its main controls."""

import sys
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
pytest.importorskip("plotly")
from streamlit.testing.v1 import AppTest  # noqa: E402

DASHBOARD = Path(__file__).resolve().parents[1] / "dashboard"
sys.path.insert(0, str(DASHBOARD))      # the pages import dashboard/common.py

PAGES = ["market", "sectors", "stocks", "risk", "portfolio"]


def run(page: str) -> AppTest:
    at = AppTest.from_file(str(DASHBOARD / "views" / f"{page}.py"), default_timeout=120)
    at.run()
    assert not at.exception, at.exception
    return at


@pytest.mark.parametrize("page", PAGES)
def test_page_runs(page):
    at = run(page)
    assert at.title[0].value


def test_app_entry_point_runs():
    at = AppTest.from_file(str(DASHBOARD / "app.py"), default_timeout=120)
    at.run()
    assert not at.exception, at.exception


def test_market_with_dividends_and_short_period():
    at = run("market")
    at.radio[0].set_value("With dividends (from 1988)").run()
    assert not at.exception
    at.slider[0].set_value((2000, 2010)).run()
    assert not at.exception
    # With dividends reinvested, two bear markets began in 2000-2010: 2000-02 and 2007-09
    assert at.metric[4].value == "2"


def test_stocks_single_selection():
    at = run("stocks")
    at.multiselect[0].set_value(["NVDA"]).run()
    assert not at.exception


def test_portfolio_minimum_variance_rebalanced():
    at = run("portfolio")
    at.selectbox[0].set_value("Minimum variance").run()
    assert not at.exception
    at.selectbox[1].set_value("Every January").run()
    assert not at.exception


def test_portfolio_custom_weights():
    at = run("portfolio")
    at.multiselect[0].set_value(["NVDA", "KO", "JPM"]).run()
    at.selectbox[0].set_value("Custom").run()
    assert not at.exception

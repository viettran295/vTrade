from playwright.sync_api import expect

from dash_components.dash_ratios import DashFinancialRatios
from .common import *


def test_fundamental_analysis(page, app_url):
    """
    Test end to end Fundamental Analysis tab individual ratio charts:
    """
    page.goto(app_url)
    page.reload()

    # Rightmost Fundamental Analysis sidebar should be removed
    expect(page.locator(".bbg-right-panel")).to_have_count(0)

    # Search for stock
    page.get_by_role("textbox", name="Stock symbol").click()
    page.get_by_role("textbox", name="Stock symbol").fill("TSLA")
    page.get_by_role("button", name="Search").click()

    # Switch to Fundamental Analysis tab
    page.locator("#fa-id").click()

    # Verify ratio group headers are visible (allow time for SEC fetch)
    expect(page.get_by_text("■ LIQUIDITY RATIOS")).to_be_visible(
        timeout=60_000
    )
    expect(page.get_by_text("■ LEVERAGE & SOLVENCY RATIOS")).to_be_visible()
    expect(page.get_by_text("■ PROFITABILITY & RETURN RATIOS")).to_be_visible()

    # Verify each individual ratio graph is rendered with a Plotly plot
    dfr = DashFinancialRatios()
    first_graph_id = dfr.ratio_graph_ids[dfr.ratio_keys[0]]
    expect(page.locator(f"#{first_graph_id} .js-plotly-plot")).to_be_visible(
        timeout=60_000
    )
    for graph_id in dfr.ratio_graph_ids.values():
        expect(page.locator(f"#{graph_id}")).to_be_visible()



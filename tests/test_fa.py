import asyncio
import concurrent.futures
import polars as pl
from strategy import StrategyCrossingMA
from utils.comm_interface import HttpComm


def _run_coro(coro):
    """Run an async coroutine even if an event loop is already active."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()

def test_app_layout_and_callbacks_load():
    import app as vtrade_app

    assert vtrade_app.app is not None
    assert vtrade_app.rc.tabs.financial_ratios is vtrade_app.rc.dash_financial_ratios

    # Rightmost Fundamental Analysis sidebar must not be present
    layout_str = repr(vtrade_app.app.layout)
    assert "bbg-right-panel" not in layout_str
    assert "fundamental-layout" not in layout_str
    assert "bbg-center-panel" in layout_str

def test_dash_financial_ratios_layout_and_callback():
    from datetime import date, timedelta
    import app as vtrade_app
    from dash_components.dash_ratios import DashFinancialRatios

    dfr = DashFinancialRatios()
    assert len(dfr.ratio_keys) == 10
    layout_repr = repr(dfr.layout())
    for key, graph_id in dfr.ratio_graph_ids.items():
        assert graph_id in layout_repr, f"Missing graph id {graph_id} for {key}"
        assert dfr.ratio_info_ids[key] in layout_repr, f"Missing info tooltip id for {key}"

    # Exercise the registered plot_fundamental_ratios callback via Dash's test client
    client = vtrade_app.app.server.test_client()
    deps = client.get("/_dash-dependencies").get_json()
    ratios_dep = next(
        (d for d in deps if "financial-ratios-layout.style" in d["output"]),
        None,
    )
    assert ratios_dep is not None
    outputs_meta = [
        {"id": gid, "property": "figure"} for gid in dfr.ratio_graph_ids.values()
    ] + [{"id": dfr.id_layout, "property": "style"}]

    # None payload hides the layout and returns empty figures
    none_resp = client.post(
        "/_dash-update-component",
        json={
            "output": ratios_dep["output"],
            "outputs": outputs_meta,
            "inputs": [{"id": "fundamental-data-cache", "property": "data", "value": None}],
            "changedPropIds": ["fundamental-data-cache.data"],
        },
    )
    assert none_resp.status_code == 200
    none_body = none_resp.get_json()["response"]
    assert none_body["financial-ratios-layout"]["style"] == {"display": "none"}

    recent = (date.today() - timedelta(days=60)).strftime("%Y-%m-%d")
    sample_payload = {
        "balance_sheet": [
            {
                "current_assets": 200,
                "current_liabilities": 100,
                "inventory": 40,
                "total_assets": 800,
                "total_equity": 500,
                "total_liabilities": 300,
                "financial_facts": {"end_date": recent, "fiscal_period": "Q1"},
            }
        ],
        "income_statement": [
            {
                "total_revenue": 1000,
                "cost_of_revenue": 400,
                "gross_profit": 600,
                "operating_income": 250,
                "net_income": 150,
                "financial_facts": {"end_date": recent, "fiscal_period": "Q1"},
            }
        ],
        "cash_flow": [],
    }
    ok_resp = client.post(
        "/_dash-update-component",
        json={
            "output": ratios_dep["output"],
            "outputs": outputs_meta,
            "inputs": [{"id": "fundamental-data-cache", "property": "data", "value": sample_payload}],
            "changedPropIds": ["fundamental-data-cache.data"],
        },
    )
    assert ok_resp.status_code == 200
    ok_body = ok_resp.get_json()["response"]
    assert ok_body["financial-ratios-layout"]["style"] == {"display": "block"}
    for graph_id in dfr.ratio_graph_ids.values():
        assert len(ok_body[graph_id]["figure"]["data"]) >= 1


def test_http_comm_accepts_non_json_content_type():
    from unittest.mock import AsyncMock, MagicMock, patch

    mock_resp = MagicMock()
    mock_resp.status = 200

    async def fake_json(content_type=None):
        assert content_type is None
        return [{"Concept": "Revenue", "Value": 100}]

    mock_resp.json = fake_json
    mock_resp.__aenter__ = AsyncMock(return_value=mock_resp)
    mock_resp.__aexit__ = AsyncMock(return_value=False)

    mock_session = MagicMock()
    mock_session.get = MagicMock(return_value=mock_resp)
    mock_session.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session.__aexit__ = AsyncMock(return_value=False)

    with patch("utils.comm_interface.aiohttp.ClientSession", return_value=mock_session):
        data = _run_coro(HttpComm.get("http://localhost:8005/AAPL"))
        assert data == [{"Concept": "Revenue", "Value": 100}]


def test_crossing_ma_with_bb_and_earnings_markers():
    strategy = StrategyCrossingMA(HttpComm)
    df_ma = pl.DataFrame({
        "datetime": ["2024-03-29", "2024-03-30", "2024-03-31", "2024-04-01"],
        "open": [100.0, 102.0, 101.0, 103.0],
        "high": [105.0, 106.0, 104.0, 107.0],
        "low": [99.0, 101.0, 100.0, 102.0],
        "close": [103.0, 105.0, 102.0, 106.0],
        "SMA_20": [101.0, 102.0, 103.0, 104.0],
        "SMA_50": [100.0, 100.5, 101.0, 101.5],
        "Sig_cross": [0, -1, 0, 1],
    })

    fig = strategy.show(df_ma)
    assert fig is not None
    trace_names = [t.name for t in fig.data]
    assert "Close price" in trace_names
    assert "SMA_20" in trace_names
    assert "SMA_50" in trace_names
    assert "Buying signal" in trace_names
    assert "Selling signal" in trace_names

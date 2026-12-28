from dash import html, dcc
import dash_bootstrap_components as dbc
import utils


RATIO_GROUPS = [
    ("■ LIQUIDITY RATIOS", ["current_ratio", "quick_ratio"]),
    ("■ LEVERAGE & SOLVENCY RATIOS", ["debt_to_equity", "debt_ratio", "equity_ratio"]),
    ("■ PROFITABILITY & RETURN RATIOS", ["gross_margin", "operating_margin", "net_margin", "roe", "roa"]),
]

RATIO_FORMULAS = {
    "current_ratio": "Current Ratio = Current Assets / Current Liabilities",
    "quick_ratio": "Quick Ratio = (Current Assets − Inventory) / Current Liabilities",
    "debt_to_equity": "Debt-to-Equity = Total Liabilities / Total Equity",
    "debt_ratio": "Debt Ratio = Total Liabilities / Total Assets",
    "equity_ratio": "Equity Ratio = Total Equity / Total Assets",
    "gross_margin": "Gross Profit Margin = (Gross Profit / Total Revenue) × 100%",
    "operating_margin": "Operating Margin = (Operating Income / Total Revenue) × 100%",
    "net_margin": "Net Profit Margin = (Net Income / Total Revenue) × 100%",
    "roe": "ROE = (Annualized Net Income / Total Equity) × 100%",
    "roa": "ROA = (Annualized Net Income / Total Assets) × 100%",
}


class DashFinancialRatios:
    def __init__(self):
        self.id_layout = "financial-ratios-layout"
        self.ratio_keys = [key for _, keys in RATIO_GROUPS for key in keys]
        self.ratio_graph_ids = {
            key: f"ratio-graph-{key.replace('_', '-')}" for key in self.ratio_keys
        }
        self.ratio_info_ids = {
            key: f"ratio-info-{key.replace('_', '-')}" for key in self.ratio_keys
        }

    def _section_header(self, title: str):
        return html.Div(
            title,
            style={
                "color": utils.colors["text"],
                "fontFamily": utils.font_mono,
                "fontSize": "15px",
                "fontWeight": "700",
                "letterSpacing": "2px",
                "padding": "4px 12px",
                "backgroundColor": "#0a0a0a",
                "borderLeft": f"3px solid {utils.colors['text']}",
                "borderBottom": "1px solid #330f00",
                "margin": "8px 0",
            },
        )

    def _ratio_grid(self, keys: list[str]):
        cols = [
            dbc.Col(
                html.Div(
                    [
                        html.I(
                            id=self.ratio_info_ids[key],
                            className="fa-solid fa-circle-info",
                            style={
                                "position": "absolute",
                                "top": "8px",
                                "right": "10px",
                                "zIndex": "10",
                                "color": "#888888",
                                "cursor": "pointer",
                                "fontSize": "14px",
                            },
                        ),
                        dbc.Tooltip(
                            RATIO_FORMULAS[key],
                            target=self.ratio_info_ids[key],
                            placement="left",
                            style={
                                "fontFamily": utils.font_mono,
                                "fontSize": "13px",
                            },
                        ),
                        dcc.Graph(
                            id=self.ratio_graph_ids[key],
                            config={"displayModeBar": False},
                            style={"height": "240px"},
                        ),
                    ],
                    style={
                        "position": "relative",
                        "backgroundColor": "#050505",
                        "border": "1px solid #330f00",
                        "marginBottom": "8px",
                    },
                ),
                width=6,
            )
            for key in keys
        ]
        return dbc.Row(cols, className="g-2")

    def layout(self):
        children = []
        for title, keys in RATIO_GROUPS:
            children.append(self._section_header(title))
            children.append(self._ratio_grid(keys))

        return html.Div(
            id=self.id_layout,
            children=children,
            style={"backgroundColor": utils.colors["background"], "padding": "4px 8px"},
        )

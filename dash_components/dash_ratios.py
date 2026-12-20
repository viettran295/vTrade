from dash import html, dcc
import dash_bootstrap_components as dbc
import utils


RATIO_GROUPS = [
    ("■ LIQUIDITY RATIOS", ["current_ratio", "quick_ratio"]),
    ("■ LEVERAGE & SOLVENCY RATIOS", ["debt_to_equity", "debt_ratio", "equity_ratio"]),
    ("■ PROFITABILITY & RETURN RATIOS", ["gross_margin", "operating_margin", "net_margin", "roe", "roa"]),
]


class DashFinancialRatios:
    def __init__(self):
        self.id_layout = "financial-ratios-layout"
        self.ratio_keys = [key for _, keys in RATIO_GROUPS for key in keys]
        self.ratio_graph_ids = {
            key: f"ratio-graph-{key.replace('_', '-')}" for key in self.ratio_keys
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
                    dcc.Graph(
                        id=self.ratio_graph_ids[key],
                        config={"displayModeBar": False},
                        style={"height": "240px"},
                    ),
                    style={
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

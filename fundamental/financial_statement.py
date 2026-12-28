from pydantic import BaseModel, PrivateAttr
from enum import Enum
from datetime import date, timedelta
import plotly.graph_objects as go
import numpy as np
import os
from collections import defaultdict

from .balance_sheet import BalanceSheet
from .cash_flow import CashFlow
from .income_statement import IncomeStatement
from .ratios import IndustryRatios
from utils.comm_interface import *


PASTEL = {
    "mint": "#A8E6CF",  # Assets / Positive
    "blue": "#8EE0ED",  # Inventory / Secondary Assets
    "peach": "#FFD8BE",  # Liabilities / Costs
    "rose": "#FFB7B2",  # Expenses / Investing
    "lavender": "#D4B5FF",  # Revenue / Totals
    "yellow": "#FFF5BA",  # Operating Cash Flow
    "cyan": "#B2F7EF",  # Financing Cash Flow
    "orange": "#FFC09F",  # Industry Benchmark
}


class Period(Enum):
    ANNUALLY = "annually"
    QUARLY = "quarly"


class FinancialStatement(BaseModel):
    balance_sheet: list[BalanceSheet] | None = []
    cash_flow: list[CashFlow] | None = []
    income_statement: list[IncomeStatement] | None = []
    industry_ratios: IndustryRatios | None = None

    _url: str = PrivateAttr(
        default=os.getenv("FUNDAMENTAL_URL", "http://fundamental:8005")
    )
    _data_fetcher: CommunicationInterface = PrivateAttr(default=None)
    _CUTOFF_YEARS = 5

    async def fetch_financial_statement(self, stock: str):
        """Fetch and parse flat SEC records from the new API."""
        endpoint = self._url + "/" + stock
        raw_records = await self._data_fetcher.get(endpoint)
        if not raw_records or not isinstance(raw_records, list):
            return None
        return self._parse_records(raw_records)

    def show_balance_sheet(self) -> go.Figure | None:
        has_balance_sheet = self.balance_sheet is not None and len(self.balance_sheet) > 0
        has_cash_flow = self.cash_flow is not None and len(self.cash_flow) > 0

        if not has_balance_sheet and not has_cash_flow:
            return None

        hover_template = "%{y:$,.2f}"
        fig = go.Figure()
        fig.update_layout(template="plotly_dark", xaxis_rangeslider_visible=False)

        if has_balance_sheet:
            bs_by_date = self._dedupe_by_date(
                self.balance_sheet, self._cutoff_years(self._CUTOFF_YEARS)
            )
            bs_items = [
                bs_by_date[d]
                for d in sorted(bs_by_date.keys())
                if any([
                    bs_by_date[d].current_assets,
                    bs_by_date[d].inventory,
                    bs_by_date[d].current_liabilities,
                    bs_by_date[d].total_assets,
                    bs_by_date[d].total_liabilities,
                ])
            ]
            dates = [item.financial_facts.end_date[:10] for item in bs_items]
            assets = [item.current_assets - item.inventory for item in bs_items]
            inventory = [item.inventory for item in bs_items]
            liabilities = [item.current_liabilities for item in bs_items]

            total_assets = [item.total_assets for item in bs_items]
            total_liabilities = [item.total_liabilities for item in bs_items]

            fig.add_trace(
                go.Bar(
                    x=dates,
                    y=assets,
                    marker_color=PASTEL["mint"],
                    hovertemplate=hover_template,
                    name="Current assets",
                    offsetgroup=0,
                ),
            )
            fig.add_trace(
                go.Bar(
                    x=dates,
                    y=inventory,
                    marker_color=PASTEL["blue"],
                    hovertemplate=hover_template,
                    name="Inventory",
                    offsetgroup=0,
                    base=assets,
                ),
            )
            fig.add_trace(
                go.Bar(
                    x=dates,
                    y=liabilities,
                    marker_color=PASTEL["peach"],
                    hovertemplate=hover_template,
                    name="Current liabilities",
                    offsetgroup=1,
                ),
            )
            fig.add_trace(
                go.Bar(
                    x=dates,
                    y=total_assets,
                    marker_color="#4ECDC4",
                    hovertemplate=hover_template,
                    name="Total assets",
                    offsetgroup=2,
                ),
            )
            fig.add_trace(
                go.Bar(
                    x=dates,
                    y=total_liabilities,
                    marker_color=PASTEL["rose"],
                    hovertemplate=hover_template,
                    name="Total liabilities",
                    offsetgroup=3,
                ),
            )

        if has_cash_flow:
            cf_by_date = self._dedupe_by_date(
                self.cash_flow, self._cutoff_years(self._CUTOFF_YEARS)
            )
            cf_items = [
                cf_by_date[d]
                for d in sorted(cf_by_date.keys())
                if any([
                    cf_by_date[d].end_cash_flow_position,
                    cf_by_date[d].financing_cash_flow,
                    cf_by_date[d].investing_cash_flow,
                    cf_by_date[d].operating_cash_flow,
                ])
            ]
            cf_dates = [item.financial_facts.end_date[:10] for item in cf_items]
            end_cash_flow = [item.end_cash_flow_position for item in cf_items]
            financing_cash_flow = [item.financing_cash_flow for item in cf_items]
            investing_cash_flow = [item.investing_cash_flow for item in cf_items]
            operating_cash_flow = [item.operating_cash_flow for item in cf_items]

            fig.add_trace(
                go.Scatter(
                    x=cf_dates,
                    y=end_cash_flow,
                    marker_color=PASTEL["mint"],
                    mode="lines+markers",
                    marker=dict(
                        size=self._scale_sizes(end_cash_flow),
                        sizemode="diameter",
                        line=dict(width=1, color="white"),
                    ),
                    hovertemplate=hover_template,
                    name="End cash flow",
                )
            )
            fig.add_trace(
                go.Scatter(
                    x=cf_dates,
                    y=financing_cash_flow,
                    marker_color=PASTEL["yellow"],
                    mode="lines+markers",
                    marker=dict(
                        size=self._scale_sizes(financing_cash_flow),
                        sizemode="diameter",
                        line=dict(width=1, color="white"),
                    ),
                    hovertemplate=hover_template,
                    name="Financing cash flow",
                )
            )
            fig.add_trace(
                go.Scatter(
                    x=cf_dates,
                    y=investing_cash_flow,
                    mode="lines+markers",
                    marker=dict(
                        size=self._scale_sizes(investing_cash_flow),
                        sizemode="diameter",
                        line=dict(width=1, color="white"),
                    ),
                    marker_color=PASTEL["cyan"],
                    hovertemplate=hover_template,
                    name="Investing cash flow",
                )
            )
            fig.add_trace(
                go.Scatter(
                    x=cf_dates,
                    y=operating_cash_flow,
                    mode="lines+markers",
                    marker_color=PASTEL["rose"],
                    marker=dict(
                        size=self._scale_sizes(operating_cash_flow),
                        sizemode="diameter",
                        line=dict(width=1, color="white"),
                    ),
                    hovertemplate=hover_template,
                    name="Operating cash flow",
                )
            )

        title = (
            "Balance Sheet & Cash Flow"
            if (has_balance_sheet and has_cash_flow)
            else ("Balance Sheet" if has_balance_sheet else "Cash Flow")
        )

        fig.update_layout(
            template="plotly_dark",
            # 'relative' stacks positive values above 0 and negative below 0
            barmode="relative",
            title_text=title,
            yaxis_title="USD",
            bargroupgap=0.1,
            xaxis=dict(
                type="category",  # Treats the date as a label rather than a timeline
                tickformat="%Y-%m-%d",
            ),
        )
        return fig

    def show_income_statement(self) -> go.Figure | None:
        if len(self.income_statement) == 0:
            return None

        is_by_date = self._dedupe_by_date(
            self.income_statement, self._cutoff_years(self._CUTOFF_YEARS)
        )
        is_items = [
            is_by_date[d]
            for d in sorted(is_by_date.keys())
            if any([
                is_by_date[d].cost_of_revenue,
                is_by_date[d].operating_expense,
                is_by_date[d].total_revenue,
                is_by_date[d].net_income,
            ])
        ]
        if not is_items:
            return None

        dates = [item.financial_facts.end_date[:10] for item in is_items]
        cost_of_revenues = [item.cost_of_revenue for item in is_items]
        operating_expenses = [item.operating_expense for item in is_items]
        total_revenue = [item.total_revenue for item in is_items]

        hover_template = "%{y:$,.2f}"
        fig = go.Figure()

        fig.add_trace(
            go.Bar(
                x=dates,
                y=cost_of_revenues,
                marker_color=PASTEL["peach"],
                hovertemplate=hover_template,
                name="Cost of Revenue",
                offsetgroup=0,
            )
        )
        fig.add_trace(
            go.Bar(
                x=dates,
                y=operating_expenses,
                marker_color=PASTEL["rose"],
                hovertemplate=hover_template,
                name="Operating Expenses",
                offsetgroup=0,
                base=cost_of_revenues,
            )
        )
        # --- Total revenue ---
        fig.add_trace(
            go.Bar(
                x=dates,
                y=total_revenue,
                marker_color=PASTEL["lavender"],
                hovertemplate=hover_template,
                name="Total Revenue",
                offsetgroup=1,
            )
        )
        fig.update_layout(template="plotly_dark", xaxis_rangeslider_visible=False)
        fig.update_layout(
            template="plotly_dark",
            # 'relative' stacks positive values above 0 and negative below 0
            barmode="relative",
            title_text="Income Statement",
            yaxis_title="USD",
            bargroupgap=0.1,
            xaxis=dict(
                type="category",  # Treats the date as a label rather than a timeline
                tickformat="%Y-%m-%d",
            ),
        )
        return fig

    def show_cash_flow(self) -> go.Figure | None:
        if len(self.cash_flow) == 0:
            return None

        cf_by_date = self._dedupe_by_date(
            self.cash_flow, self._cutoff_years(self._CUTOFF_YEARS)
        )
        cf_items = [
            cf_by_date[d]
            for d in sorted(cf_by_date.keys())
            if any([
                cf_by_date[d].end_cash_flow_position,
                cf_by_date[d].financing_cash_flow,
                cf_by_date[d].investing_cash_flow,
                cf_by_date[d].operating_cash_flow,
            ])
        ]
        if not cf_items:
            return None

        dates = [item.financial_facts.end_date[:10] for item in cf_items]
        end_cash_flow = [item.end_cash_flow_position for item in cf_items]
        financing_cash_flow = [item.financing_cash_flow for item in cf_items]
        investing_cash_flow = [item.investing_cash_flow for item in cf_items]
        operating_cash_flow = [item.operating_cash_flow for item in cf_items]

        hover_template = "%{y:$,.2f}"
        fig = go.Figure()
        fig.update_layout(template="plotly_dark", xaxis_rangeslider_visible=False)
        fig.add_trace(
            go.Scatter(
                x=dates,
                y=end_cash_flow,
                marker_color=PASTEL["mint"],
                mode="lines+markers",  # Ensure markers are visible
                marker=dict(
                    size=self._scale_sizes(end_cash_flow),
                    sizemode="diameter",
                    line=dict(width=1, color="white"),
                ),
                hovertemplate=hover_template,
                name="End cash flow",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=dates,
                y=financing_cash_flow,
                marker_color=PASTEL["yellow"],
                marker=dict(
                    size=self._scale_sizes(financing_cash_flow),
                    sizemode="diameter",
                    line=dict(width=1, color="white"),
                ),
                hovertemplate=hover_template,
                name="Financing cash flow",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=dates,
                y=investing_cash_flow,
                marker=dict(
                    size=self._scale_sizes(investing_cash_flow),
                    sizemode="diameter",
                    line=dict(width=1, color="white"),
                ),
                marker_color=PASTEL["cyan"],
                hovertemplate=hover_template,
                name="Investing cash flow",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=dates,
                y=operating_cash_flow,
                marker_color=PASTEL["rose"],
                marker=dict(
                    size=self._scale_sizes(operating_cash_flow),
                    sizemode="diameter",
                    line=dict(width=1, color="white"),
                ),
                hovertemplate=hover_template,
                name="Operating cash flow",
            )
        )
        fig.update_layout(
            template="plotly_dark",
            # 'relative' stacks positive values above 0 and negative below 0
            barmode="relative",
            title_text="Cash Flow",
            yaxis_title="USD",
            bargroupgap=0.1,
            xaxis=dict(
                type="category",  # Treats the date as a label rather than a timeline
                tickformat="%Y-%m-%d",
            ),
        )
        return fig

    def show_all_financial_ratios(self) -> dict[str, go.Figure | None]:
        """Generate dedicated figures for all financial ratios."""
        computed = self._compute_ratios(self._CUTOFF_YEARS)
        return {
            spec["key"]: self.show_ratio(spec["key"], series=computed.get(spec["key"], []))
            for spec in self._ratio_specs()
        }

    def show_ratio(self, ratio_key: str, series: list[dict] | None = None) -> go.Figure | None:
        """Build a chart for a single financial ratio."""
        spec = next((s for s in self._ratio_specs() if s["key"] == ratio_key), None)
        if spec is None:
            return None

        fig = go.Figure()
        if not series:
            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="#050505",
                plot_bgcolor="#050505",
                height=240,
                margin=dict(l=40, r=15, t=32, b=30),
                title=dict(
                    text=spec["title"],
                    font=dict(color="#ff6600", size=13, family="Courier Prime, monospace"),
                    x=0.02,
                ),
                annotations=[
                    dict(
                        text="NO DATA",
                        xref="paper",
                        yref="paper",
                        x=0.5,
                        y=0.5,
                        showarrow=False,
                        font=dict(color="#666666", size=14, family="Courier Prime, monospace"),
                    )
                ],
            )
            return fig

        dates = [pt["date"] for pt in series]
        vals = [pt["value"] for pt in series]
        periods = [pt["period"] or "-" for pt in series]
        unit = spec["unit"]
        color = spec["color"]

        fig.add_trace(
            go.Scatter(
                x=dates,
                y=vals,
                mode="lines+markers",
                name=spec["title"],
                line=dict(color=color, width=2),
                marker=dict(color=color, size=6),
                fill="tozeroy",
                fillcolor="rgba(255, 102, 0, 0.06)" if color == "#ff6600" else "rgba(0, 204, 255, 0.05)",
                customdata=periods,
                hovertemplate=(
                    "Date: %{x}<br>"
                    "Period: %{customdata}<br>"
                    f"Value: %{{y:.2f}}{unit}<extra></extra>"
                ),
            )
        )

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#050505",
            plot_bgcolor="#050505",
            height=240,
            margin=dict(l=45, r=15, t=34, b=30),
            title=dict(
                text=spec["title"],
                font=dict(color="#ff6600", size=13, family="Courier Prime, monospace"),
                x=0.02,
            ),
            xaxis=dict(
                type="category",
                tickfont=dict(color="#888888", size=11, family="Courier Prime, monospace"),
                gridcolor="#1a0a00",
                nticks=6,
            ),
            yaxis=dict(
                ticksuffix=unit,
                tickfont=dict(color="#888888", size=11, family="Courier Prime, monospace"),
                gridcolor="#1a0a00",
                zerolinecolor="#330f00",
            ),
            showlegend=bool(self.industry_ratios and spec["ind_attr"]),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                font=dict(color="#cccccc", size=11, family="Courier Prime, monospace"),
            ),
        )
        return fig

    @staticmethod
    def _scale_sizes(nums, min_size=5, max_size=14):
        if not nums:
            return []
        abs_vals = np.abs(nums)
        if abs_vals.max() == abs_vals.min():
            return [min_size] * len(nums)
        return [
            min_size
            + (v - abs_vals.min())
            / (abs_vals.max() - abs_vals.min())
            * (max_size - min_size)
            for v in abs_vals
        ]

    @staticmethod
    def _pick(values: list) -> int:
        """Return first non-zero value from a list of raw concept values, or 0."""
        for v in values:
            if v is not None and v != 0:
                return int(v)
        return 0

    def _parse_records(self, records: list) -> dict:
        """
        Convert flat list of SEC dicts into the structured payload
        expected by FinancialStatement (balance_sheet, cash_flow, income_statement).

        Each record has: CIK, Concept, EndDate, FiscalPeriod, Label, StartDate,
                         StatementType, Ticker, Unit, Value.
        """
        # Bucket records: grouped[statement_type][(end_date, fiscal_period)][concept] = [values]
        grouped: dict[str, dict[tuple, dict[str, list]]] = {
            "balance_sheet": defaultdict(lambda: defaultdict(list)),
            "income_statement": defaultdict(lambda: defaultdict(list)),
            "cash_flow": defaultdict(lambda: defaultdict(list)),
        }
        start_dates: dict[str, dict[tuple, dict[str, str]]] = {
            "balance_sheet": {},
            "income_statement": {},
            "cash_flow": {},
        }

        for rec in records:
            st = rec.get("StatementType", "")
            if st not in grouped:
                continue
            key = (rec.get("EndDate", ""), rec.get("FiscalPeriod", ""))
            concept = rec.get("Concept", "")
            value = rec.get("Value")
            if value is not None:
                grouped[st][key][concept].append(value)
                sd = rec.get("StartDate", "")
                if sd and concept not in start_dates[st].get(key, {}):
                    start_dates[st].setdefault(key, {})[concept] = sd

        def _pick_start_date(st: str, key: tuple, preferred_concepts: tuple[str, ...]) -> str:
            sd_map = start_dates[st].get(key, {})
            for c in preferred_concepts:
                if c in sd_map:
                    return sd_map[c]
            return next(iter(sd_map.values()), "")

        # --- Balance Sheet ---
        balance_sheet_list = []
        for (end_date, fiscal_period), concepts in grouped["balance_sheet"].items():
            if not end_date:
                continue
            total_assets_val = self._pick(concepts.get("TotalAssets", []))
            total_equity_val = self._pick(concepts.get("TotalEquity", []))
            total_liabilities_val = self._pick(concepts.get("TotalLiabilities", []))
            # Some filers (e.g. AMZN) omit TotalLiabilities XBRL tag; derive from Assets - Equity
            if total_liabilities_val == 0 and total_assets_val > 0 and 0 < total_equity_val <= total_assets_val:
                total_liabilities_val = total_assets_val - total_equity_val
            entry = {
                "current_assets": self._pick(concepts.get("TotalCurrentAssets", [])),
                "current_liabilities": self._pick(concepts.get("TotalCurrentLiabilities", [])),
                "inventory": self._pick(concepts.get("Inventory", [])),
                "total_assets": total_assets_val,
                "total_equity": total_equity_val,
                "total_liabilities": total_liabilities_val,
                "financial_facts": {
                    "accn": "",
                    "start_date": "",
                    "end_date": end_date,
                    "filed_date": "",
                    "fiscal_period": fiscal_period,
                    "form_report": "",
                    "frame": "",
                },
            }
            if any(
                entry[k] != 0
                for k in ("current_assets", "current_liabilities", "inventory", "total_assets", "total_equity", "total_liabilities")
            ):
                balance_sheet_list.append(entry)

        # --- Income Statement ---
        income_statement_list = []
        for (end_date, fiscal_period), concepts in grouped["income_statement"].items():
            if not end_date:
                continue
            entry = {
                "cost_and_expense": 0,
                "cost_and_expenses": 0,
                "cost_of_revenue": self._pick(concepts.get("CostOfRevenue", [])),
                "gross_profit": self._pick(concepts.get("GrossProfit", [])),
                "net_income": self._pick(concepts.get("NetIncome", [])),
                "operating_expense": self._pick(concepts.get("OperatingExpenses", [])),
                "operating_income": self._pick(concepts.get("OperatingIncome", [])),
                "total_revenue": self._pick(concepts.get("Revenue", [])),
                "financial_facts": {
                    "accn": "",
                    "start_date": _pick_start_date("income_statement", (end_date, fiscal_period), ("Revenue", "NetIncome")),
                    "end_date": end_date,
                    "filed_date": "",
                    "fiscal_period": fiscal_period,
                    "form_report": "",
                    "frame": "",
                },
            }
            if any(
                entry[k] != 0
                for k in ("cost_of_revenue", "gross_profit", "net_income", "operating_expense", "operating_income", "total_revenue")
            ):
                income_statement_list.append(entry)

        # --- Cash Flow ---
        cash_flow_list = []
        for (end_date, fiscal_period), concepts in grouped["cash_flow"].items():
            if not end_date:
                continue
            entry = {
                "end_cash_flow_position": self._pick(concepts.get("NetCashChange", [])),
                "financing_cash_flow": self._pick(concepts.get("FinancingActivitiesCashFlow", [])),
                "investing_cash_flow": self._pick(concepts.get("InvestingActivitiesCashFlow", [])),
                "operating_cash_flow": self._pick(concepts.get("OperatingActivitiesCashFlow", [])),
                "financial_facts": {
                    "accn": "",
                    "start_date": _pick_start_date("cash_flow", (end_date, fiscal_period), ("OperatingActivitiesCashFlow", "NetCashChange")),
                    "end_date": end_date,
                    "filed_date": "",
                    "fiscal_period": fiscal_period,
                    "form_report": "",
                    "frame": "",
                },
            }
            if any(
                entry[k] != 0
                for k in ("end_cash_flow_position", "financing_cash_flow", "investing_cash_flow", "operating_cash_flow")
            ):
                cash_flow_list.append(entry)

        def _dedupe_and_sort_desc(items: list[dict]) -> list[dict]:
            by_date: dict[str, dict] = {}
            for item in items:
                d = item["financial_facts"]["end_date"][:10]
                is_fy = item["financial_facts"]["fiscal_period"] == "FY"
                nonzero_count = sum(1 for k, v in item.items() if k != "financial_facts" and v != 0)
                existing = by_date.get(d)
                if existing is None:
                    by_date[d] = item
                else:
                    ex_fy = existing["financial_facts"]["fiscal_period"] == "FY"
                    ex_nz = sum(1 for k, v in existing.items() if k != "financial_facts" and v != 0)
                    if (is_fy and not ex_fy) or (is_fy == ex_fy and nonzero_count > ex_nz):
                        by_date[d] = item
            return sorted(
                by_date.values(),
                key=lambda x: (
                    x["financial_facts"]["end_date"],
                    1 if x["financial_facts"]["fiscal_period"] == "FY" else 0,
                ),
                reverse=True,
            )

        return {
            "balance_sheet": _dedupe_and_sort_desc(balance_sheet_list),
            "income_statement": _dedupe_and_sort_desc(income_statement_list),
            "cash_flow": _dedupe_and_sort_desc(cash_flow_list),
        }

    @staticmethod
    def _cutoff_years(cutoff_years: int) -> str:
        return (date.today() - timedelta(days=cutoff_years * 365 + 2)).strftime("%Y-%m-%d")

    @staticmethod
    def _dedupe_by_date(items: list | None, cutoff: str | None = None) -> dict:
        """Map end_date -> statement item, preferring FY over quarterly on same date."""
        by_date = {}
        for item in items:
            if not item.financial_facts or not item.financial_facts.end_date:
                continue
            d = item.financial_facts.end_date[:10]
            if cutoff and d < cutoff:
                continue
            existing = by_date.get(d)
            if existing is None or (
                item.financial_facts.fiscal_period == "FY"
                and existing.financial_facts.fiscal_period != "FY"
            ):
                by_date[d] = item
        return by_date

    @staticmethod
    def _ratio_specs() -> list[dict]:
        """Metadata and computation formulas for each individual financial ratio."""
        def _gross_profit_margin(bs, inc):
            if not inc or not inc.total_revenue:
                return None
            if inc.gross_profit:
                return (inc.gross_profit / inc.total_revenue) * 100.0
            if inc.cost_of_revenue:
                return ((inc.total_revenue - inc.cost_of_revenue) / inc.total_revenue) * 100.0
            return None

        return [
            {
                "key": "current_ratio",
                "title": "CURRENT RATIO (5Y)",
                "unit": "x",
                "color": "#ff6600",
                "ind_attr": "current_ratio",
                "ind_scale": 1.0,
                "fn": lambda bs, inc: (bs.current_assets / bs.current_liabilities)
                if (bs and bs.current_liabilities) else None,
            },
            {
                "key": "quick_ratio",
                "title": "QUICK RATIO (5Y)",
                "unit": "x",
                "color": "#00ccff",
                "ind_attr": "quick_ratio",
                "ind_scale": 1.0,
                "fn": lambda bs, inc: ((bs.current_assets - bs.inventory) / bs.current_liabilities)
                if (bs and bs.current_liabilities) else None,
            },
            {
                "key": "debt_to_equity",
                "title": "DEBT-TO-EQUITY RATIO (5Y)",
                "unit": "x",
                "color": "#ff9933",
                "ind_attr": "debt_to_equity_ratio",
                "ind_scale": 1.0,
                "fn": lambda bs, inc: (bs.total_liabilities / bs.total_equity)
                if (bs and bs.total_equity) else None,
            },
            {
                "key": "debt_ratio",
                "title": "DEBT RATIO (5Y)",
                "unit": "x",
                "color": "#ff5555",
                "ind_attr": "debt_ratio",
                "ind_scale": 1.0,
                "fn": lambda bs, inc: (bs.total_liabilities / bs.total_assets)
                if (bs and bs.total_assets) else None,
            },
            {
                "key": "equity_ratio",
                "title": "EQUITY RATIO (5Y)",
                "unit": "x",
                "color": "#00cc66",
                "ind_attr": "equity_ratio",
                "ind_scale": 1.0,
                "fn": lambda bs, inc: (bs.total_equity / bs.total_assets)
                if (bs and bs.total_assets) else None,
            },
            {
                "key": "gross_margin",
                "title": "GROSS PROFIT MARGIN (5Y)",
                "unit": "%",
                "color": "#A8E6CF",
                "ind_attr": "gross_profit_margin",
                "ind_scale": 100.0,
                "fn": _gross_profit_margin,
            },
            {
                "key": "operating_margin",
                "title": "OPERATING MARGIN (5Y)",
                "unit": "%",
                "color": "#8EE0ED",
                "ind_attr": "operating_grofit_margin",
                "ind_scale": 100.0,
                "fn": lambda bs, inc: (inc.operating_income / inc.total_revenue) * 100.0
                if (inc and inc.total_revenue and inc.operating_income) else None,
            },
            {
                "key": "net_margin",
                "title": "NET PROFIT MARGIN (5Y)",
                "unit": "%",
                "color": "#D4B5FF",
                "ind_attr": "net_grofit_margin",
                "ind_scale": 100.0,
                "fn": lambda bs, inc: (inc.net_income / inc.total_revenue) * 100.0
                if (inc and inc.total_revenue and inc.net_income) else None,
            },
            {
                "key": "roe",
                "title": "RETURN ON EQUITY - ROE (5Y)",
                "unit": "%",
                "color": "#FFD8BE",
                "ind_attr": None,
                "ind_scale": 100.0,
                "fn": lambda bs, inc: (inc.net_income / bs.total_equity) * 100.0
                if (bs and inc and bs.total_equity and inc.net_income) else None,
            },
            {
                "key": "roa",
                "title": "RETURN ON ASSETS - ROA (5Y)",
                "unit": "%",
                "color": "#FFF5BA",
                "ind_attr": None,
                "ind_scale": 100.0,
                "fn": lambda bs, inc: (inc.net_income / bs.total_assets) * 100.0
                if (bs and inc and bs.total_assets and inc.net_income) else None,
            },
        ]

    def _compute_ratios(self, cutoff_years: int) -> dict[str, list[dict]]:
        """Compute each financial ratio chronologically"""
        cutoff = self._cutoff_years(cutoff_years)
        bs_by_date = self._dedupe_by_date(self.balance_sheet, cutoff)
        is_by_date = self._dedupe_by_date(self.income_statement, cutoff)
        all_dates = sorted(set(bs_by_date.keys()) | set(is_by_date.keys()))

        results: dict[str, list[dict]] = {spec["key"]: [] for spec in self._ratio_specs()}
        for d in all_dates:
            bs = bs_by_date.get(d)
            inc = is_by_date.get(d)
            period = ""
            if bs and bs.financial_facts and bs.financial_facts.fiscal_period:
                period = bs.financial_facts.fiscal_period
            elif inc and inc.financial_facts and inc.financial_facts.fiscal_period:
                period = inc.financial_facts.fiscal_period

            for spec in self._ratio_specs():
                val = spec["fn"](bs, inc)
                if val is not None:
                    results[spec["key"]].append({
                        "date": d,
                        "period": period,
                        "value": round(val, 2),
                    })
        return results

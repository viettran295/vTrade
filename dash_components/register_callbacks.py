from dash import callback, Input, Output, State
import asyncio

from utils.comm_interface import *
from strategy import StrategyCrossingMA, StrategyRSI, StrategyBollingerBands
from fundamental import FinancialStatement
from common import FUNDAMENTAL_DATA_CACHE_ID

from .dash_crossing_ma import DashCrossingMA
from .dash_rsi import DashRSI
from .dash_bb import DashBollingerBands
from .dash_checklist import DashChecklist
from .dash_tabs import DashTabs
from .dash_balance_sheet import DashBalanceSheet
from .dash_income_statement import DashIncomeStatement
from .dash_ratios import DashFinancialRatios
from .dash_fundamental_analysis import DashFundamentalAnalysis


class RegisterCallbacks:
    def __init__(self):
        self.x_ma = DashCrossingMA()
        self.dash_rsi = DashRSI()
        self.dash_bb = DashBollingerBands()
        self.dash_balance_sheet = DashBalanceSheet()
        self.dash_income_statement = DashIncomeStatement()
        self.dash_financial_ratios = DashFinancialRatios()
        self.fa = DashFundamentalAnalysis()
        self.checklist = DashChecklist()
        self.tabs = DashTabs(
            x_ma=self.x_ma,
            rsi=self.dash_rsi,
            bb=self.dash_bb,
            balance_sheet=self.dash_balance_sheet,
            income_statement=self.dash_income_statement,
            financial_ratios=self.dash_financial_ratios,
        )

        self.not_display = {}, {"display": "none"}
        self.display = {"display": "block"}

        self.strategy_x_ma = StrategyCrossingMA(HttpComm)
        self.strategy_rsi = StrategyRSI(HttpComm)
        self.strategy_bb = StrategyBollingerBands(HttpComm)
        self.strategy_name = ""

        self.financial_statement = FinancialStatement()
        self.financial_statement._data_fetcher = HttpComm

    def register_MA_plot_callbacks(self):
        @callback(
            Output(self.x_ma.crossing_ma_graph, "figure"),
            Output(self.x_ma.id_layout, "style"),
            Input(self.x_ma.apply_crossing_ma_button, "n_clicks"),
            Input("activate-search", "data"),
            Input(self.checklist.id, "value"),
            Input(FUNDAMENTAL_DATA_CACHE_ID, "data"),
            State("search-stock", "value"),
            State(self.x_ma.short_ma_input, "value"),
            State(self.x_ma.long_ma_input, "value"),
            State(self.x_ma.ma_types, "value"),
        )
        def plot_crossing_ma(
            _,
            __,
            checklist,
            fundamental_data,
            search_stock,
            short_ma: int = 20,
            long_ma: int = 50,
            ma_type: str = "SMA",
        ):
            if self.checklist.x_ma_val not in checklist:
                return self.not_display

            if search_stock:
                try:
                    df = asyncio.run(
                        self.strategy_x_ma.fetch_cross_ma_signal(
                            search_stock, short_ma, long_ma, ma_type
                        )
                    )
                    if fundamental_data:
                        try:
                            self.financial_statement.model_validate(fundamental_data)
                        except Exception as e_ed:
                            logger.error(f"Error extracting earnings dates: {e_ed}")

                    if df is not None and not df.is_empty():
                        return (
                            self.strategy_x_ma.show(df, stock=search_stock),
                            self.display,
                        )
                    else:
                        return (
                            self.strategy_x_ma.show_no_data(stock=search_stock),
                            self.display,
                        )
                except Exception as e:
                    logger.error(f"Error plotting crossing MA: {e}")
                    return (
                        self.strategy_x_ma.show_no_data(
                            stock=search_stock, message="ERROR FETCHING DATA"
                        ),
                        self.display,
                    )
            return self.strategy_x_ma.show_no_data(stock=""), self.display

    def register_best_performance_MA(self):
        @callback(
            Output(self.x_ma.crossing_ma_graph, "figure", allow_duplicate=True),
            Output(self.x_ma.id_layout, "style", allow_duplicate=True),
            Input(self.x_ma.bestperf_button, "n_clicks"),
            State("search-stock", "value"),
            State(self.x_ma.ma_types, "value"),
            prevent_initial_call=True,
        )
        def plot_best_performance_ma(
            _,
            search_stock,
            ma_type: str = "SMA",
        ):
            if search_stock:
                try:
                    df = asyncio.run(
                        self.strategy_x_ma.fetch_best_performance(search_stock, ma_type)
                    )
                    if df is not None:
                        return self.strategy_x_ma.show(df), self.display
                except Exception as e:
                    logger.error(f"Error plotting best performance crossing MA: {e}")
                    return self.not_display
            return self.not_display

    def register_best_performance_RSI(self):
        @callback(
            Output(self.dash_rsi.rsi_graph_id, "figure", allow_duplicate=True),
            Output(self.dash_rsi.id_layout, "style", allow_duplicate=True),
            Input(self.dash_rsi.bestperf_button, "n_clicks"),
            State("search-stock", "value"),
            prevent_initial_call=True,
        )
        def plot_best_performance_rsi(
            _,
            search_stock,
        ):
            if search_stock:
                try:
                    df = asyncio.run(
                        self.strategy_rsi.fetch_best_performance(search_stock)
                    )
                    if df is not None and not df.is_empty():
                        return self.strategy_rsi.show(df, stock=search_stock), self.display
                    else:
                        return (
                            self.strategy_rsi.show_no_data(
                                stock=search_stock, message="NO OPTIMIZATION DATA AVAILABLE"
                            ),
                            self.display,
                        )
                except Exception as e:
                    logger.error(f"Error plotting best performance RSI: {e}")
                    return (
                        self.strategy_rsi.show_no_data(
                            stock=search_stock, message="ERROR FETCHING OPTIMIZATION DATA"
                        ),
                        self.display,
                    )
            return (
                self.strategy_rsi.show_no_data(
                    stock="", message="NO SECURITY SELECTED"
                ),
                self.display,
            )

    def register_RSI_plot_callback(self):
        @callback(
            Output(self.dash_rsi.rsi_graph_id, "figure"),
            Output(self.dash_rsi.id_layout, "style"),
            Input(self.checklist.id, "value"),
            State("search-stock", "value"),
        )
        def plot_rsi(checklist, search_stock):
            if self.checklist.rsi_val in checklist:
                if search_stock:
                    try:
                        df_rsi = asyncio.run(
                            self.strategy_rsi.fetch_rsi_signal(search_stock)
                        )
                        if df_rsi is not None and not df_rsi.is_empty():
                            return self.strategy_rsi.show(df_rsi, stock=search_stock), self.display
                        else:
                            return (
                                self.strategy_rsi.show_no_data(stock=search_stock),
                                self.display,
                            )
                    except Exception as e:
                        logger.error(f"Error plotting RSI: {e}")
                        return (
                            self.strategy_rsi.show_no_data(
                                stock=search_stock, message="ERROR FETCHING RSI DATA"
                            ),
                            self.display,
                        )
                else:
                    return self.strategy_rsi.show_no_data(stock=""), self.display
            else:
                return self.not_display

    def register_BB_plot_callback(self):
        @callback(
            Output(self.dash_bb.bb_graph_id, "figure"),
            Output(self.dash_bb.id_layout, "style"),
            Input(self.checklist.id, "value"),
            State("search-stock", "value"),
        )
        def plot_bb(checklist, search_stock):
            if self.checklist.bb_val in checklist:
                if search_stock:
                    try:
                        df_bb = asyncio.run(self.strategy_bb.fetch_bb_signal(search_stock))
                        if df_bb is not None and not df_bb.is_empty():
                            return self.strategy_bb.show(df_bb, stock=search_stock), self.display
                        else:
                            return (
                                self.strategy_bb.show_no_data(stock=search_stock),
                                self.display,
                            )
                    except Exception as e:
                        logger.error(f"Error plotting Bollinger Bands: {e}")
                        return (
                            self.strategy_bb.show_no_data(
                                stock=search_stock, message="ERROR FETCHING BOLLINGER BANDS DATA"
                            ),
                            self.display,
                        )
                else:
                    return self.strategy_bb.show_no_data(stock=""), self.display
            else:
                return self.not_display

    def register_best_performance_BB(self):
        @callback(
            Output(self.dash_bb.bb_graph_id, "figure", allow_duplicate=True),
            Output(self.dash_bb.id_layout, "style", allow_duplicate=True),
            Input(self.dash_bb.bestperf_button, "n_clicks"),
            State("search-stock", "value"),
            prevent_initial_call=True,
        )
        def plot_best_performance_bb(
            _,
            search_stock,
        ):
            if search_stock:
                try:
                    df = asyncio.run(
                        self.strategy_bb.fetch_best_performance(search_stock)
                    )
                    if df is not None and not df.is_empty():
                        return self.strategy_bb.show(df, stock=search_stock), self.display
                    else:
                        return (
                            self.strategy_bb.show_no_data(
                                stock=search_stock, message="NO OPTIMIZATION DATA AVAILABLE"
                            ),
                            self.display,
                        )
                except Exception as e:
                    logger.error(f"Error plotting best performance BB: {e}")
                    return (
                        self.strategy_bb.show_no_data(
                            stock=search_stock, message="ERROR FETCHING OPTIMIZATION DATA"
                        ),
                        self.display,
                    )
            return (
                self.strategy_bb.show_no_data(
                    stock="", message="NO SECURITY SELECTED"
                ),
                self.display,
            )

    def register_fundamental_balance_sheet(self):
        @callback(
            Output(self.dash_balance_sheet.id_balance_sheet_graph, "figure"),
            Output(self.dash_balance_sheet.id_layout, "style"),
            Input(FUNDAMENTAL_DATA_CACHE_ID, "data"),
            prevent_initial_call=True,
        )
        def plot_fundamental_balance_sheet(data):
            try:
                if data is not None:
                    validated_fs = self.financial_statement.model_validate(data)
                    if validated_fs.balance_sheet or validated_fs.cash_flow:
                        return (
                            validated_fs.show_balance_sheet(),
                            self.display,
                        )
            except Exception as e:
                logger.error(f"Error showing balance sheet: {e}")
                return self.not_display
            return self.not_display

    def register_fundamental_income_statement(self):
        @callback(
            Output(self.dash_income_statement.id_cash_flow_graph, "figure"),
            Output(self.dash_income_statement.id_layout, "style"),
            Input(FUNDAMENTAL_DATA_CACHE_ID, "data"),
            prevent_initial_call=True,
        )
        def plot_fundamental_income_statement(data):
            try:
                if data is not None:
                    validated_fs = self.financial_statement.model_validate(data)
                    if validated_fs.income_statement:
                        return (
                            validated_fs.show_income_statement(),
                            self.display,
                        )
            except Exception as e:
                logger.error(f"Error showing income statement: {e}")
                return self.not_display
            return self.not_display

    def register_fundamental_ratios(self):
        ratio_keys = self.dash_financial_ratios.ratio_keys
        outputs = [
            Output(self.dash_financial_ratios.ratio_graph_ids[k], "figure")
            for k in ratio_keys
        ] + [Output(self.dash_financial_ratios.id_layout, "style")]

        @callback(
            *outputs,
            Input(FUNDAMENTAL_DATA_CACHE_ID, "data"),
            prevent_initial_call=True,
        )
        def plot_fundamental_ratios(data):
            empty = [{} for _ in ratio_keys] + [{"display": "none"}]
            try:
                if data is not None:
                    validated_fs = self.financial_statement.model_validate(data)
                    if (
                        validated_fs.balance_sheet
                        or validated_fs.income_statement
                        or validated_fs.industry_ratios
                    ):
                        figs = validated_fs.show_all_financial_ratios()
                        return [figs.get(k) or {} for k in ratio_keys] + [self.display]
            except Exception as e:
                logger.error(f"Error showing financial ratios: {e}")
                return empty
            return empty

        @callback(
            Output("fa-empty-state", "children"),
            Output("fa-empty-state", "style"),
            Input(FUNDAMENTAL_DATA_CACHE_ID, "data"),
            State("search-stock", "value"),
            prevent_initial_call=True,
        )
        def show_fundamental_empty_state(data, search_stock):
            if data is None:
                ticker = (search_stock or "").strip().upper()
                msg = (
                    f"⚠ NO FUNDAMENTAL DATA AVAILABLE FOR '{ticker}'"
                    if ticker
                    else "⚠ NO SECURITY SELECTED"
                )
                return msg, {
                    "display": "block",
                    "color": "#ff6600",
                    "fontFamily": "Courier Prime, monospace",
                    "fontSize": "14px",
                    "fontWeight": "700",
                    "letterSpacing": "2px",
                    "textAlign": "center",
                    "padding": "32px 16px",
                    "margin": "16px",
                    "backgroundColor": "#0a0a0a",
                    "border": "1px solid #330f00",
                }
            return "", {"display": "none"}

    def register_fundamental_analysis_callbacks(self):
        @callback(
            Output(self.fa.current_ratio_val_id, "children"),
            Output(self.fa.current_ratio_sub_id, "children"),
            Output(self.fa.quick_ratio_val_id, "children"),
            Output(self.fa.quick_ratio_sub_id, "children"),
            Output(self.fa.gauge_graph_id, "figure"),
            Output(self.fa.revenue_graph_id, "figure"),
            Input(FUNDAMENTAL_DATA_CACHE_ID, "data"),
            prevent_initial_call=True,
        )
        def update_intelligence(data):
            if data is not None:
                try:
                    validated_fs = self.financial_statement.model_validate(data)
                    lr = validated_fs.get_liquidity_ratios()
                    cr_val = f"{lr['current_ratio']:.2f}" if lr["current_ratio"] is not None else "--"
                    cr_sub = f"Peer Med: {lr['peer_current_ratio']:.2f}" if lr["peer_current_ratio"] is not None else "Peer Med: --"
                    qr_val = f"{lr['quick_ratio']:.2f}" if lr["quick_ratio"] is not None else "--"
                    qr_sub = f"Peer Med: {lr['peer_quick_ratio']:.2f}" if lr["peer_quick_ratio"] is not None else "Peer Med: --"

                    gauge_fig = validated_fs.show_debt_to_equity_gauge()
                    revenue_fig = validated_fs.show_quarterly_revenue_bars()

                    return (
                        cr_val,
                        cr_sub,
                        qr_val,
                        qr_sub,
                        gauge_fig or {},
                        revenue_fig or {},
                    )
                except Exception as e:
                    logger.error(f"Error updating SEC Intelligence: {e}")

            return "--", "Peer Med: --", "--", "Peer Med: --", {}, {}



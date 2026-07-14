from __future__ import annotations

from typing import Optional

import pandas as pd


correlated_assets = {
    "XAUUSD": {
        "inverse": ["NAS100", "SPX500"],
        "direct": ["USDCHF"],
    },
    "BTCUSD": {
        "direct": ["NASDAQ", "SPX500"],
        "inverse": ["DXY"],
    },
    "DXY": {
        "inverse": ["EURUSD", "GBPUSD", "AUDUSD"],
        "direct": ["USDJPY", "US10Y"],
    },
    "US10Y": {
        "inverse": ["XAUUSD"],
        "direct": ["DXY"],
    },
    "WTI": {
        "direct": ["CADUSD"],
        "inverse": ["USDJPY"],
    },
}


def _get_price_series(asset_df, price_column=None):
    if asset_df is None or asset_df.empty:
        return None

    if price_column is None:
        for candidate in ("Close", "close", "ClosePrice", "close_price", "price", "Price"):
            if candidate in asset_df.columns:
                price_column = candidate
                break

    if price_column is None or price_column not in asset_df.columns:
        return None

    return asset_df[price_column]


def get_asset_sentiment(asset_df, threshold=0.01, price_column=None):
    price_series = _get_price_series(asset_df, price_column=price_column)
    if price_series is None or len(price_series) < 2:
        return "neutral"

    ret = price_series.pct_change().dropna().iloc[-1]

    if ret > threshold:
        return "bullish"
    if ret < -threshold:
        return "bearish"
    return "neutral"


def cross_asset_sentiment(primary_df, correlated_df, threshold=0.01, price_column=None):
    corr_sent = get_asset_sentiment(correlated_df, threshold=threshold, price_column=price_column)
    if corr_sent == "bullish":
        return "bearish"
    if corr_sent == "bearish":
        return "bullish"
    return "neutral"


def get_correlated_asset_plan(symbol: Optional[str]):
    if symbol is None:
        return None

    upper_symbol = str(symbol).upper()

    if upper_symbol in {"XAUUSD", "XAU", "GOLD"}:
        return {"symbol": "SPX500", "relation": "inverse"}
    if upper_symbol in {"BTCUSD", "BTC", "BITCOIN"}:
        return {"symbol": "SPX500", "relation": "direct"}
    if upper_symbol in {"EURUSD", "GBPUSD", "AUDUSD", "USDJPY", "USDCHF", "USDCAD"}:
        return {"symbol": "DXY", "relation": "inverse"}
    if upper_symbol in {"NAS100", "NASDAQ", "SPX500", "US30", "GER40", "UK100"}:
        return {"symbol": "XAUUSD", "relation": "inverse"}
    if upper_symbol in {"WTI", "OIL", "CL", "USOIL"}:
        return {"symbol": "CADUSD", "relation": "direct"}
    return None


def get_relation_signal(primary_symbol, primary_df, correlated_df, relation="direct", threshold=0.01, price_column=None):
    corr_sent = get_asset_sentiment(correlated_df, threshold=threshold, price_column=price_column)
    if corr_sent == "neutral":
        return 0

    if relation == "inverse":
        return 1 if corr_sent == "bearish" else -1 if corr_sent == "bullish" else 0

    return 1 if corr_sent == "bullish" else -1 if corr_sent == "bearish" else 0

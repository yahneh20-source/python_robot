# Dictionary of correlated assets
correlated_assets = {
    "XAUUSD": {  # Gold
        "inverse": ["NAS100", "SPX500"],  # Equities often fall when gold rises
        "direct": ["USDCHF"]              # Safe-haven flows
    },
    "BTCUSD": {
        "direct": ["NASDAQ", "SPX500"],   # Crypto often trades like risk assets
        "inverse": ["DXY"]                # Strong dollar hurts BTC
    },
    "DXY": {  # US Dollar Index
        "inverse": ["EURUSD", "GBPUSD", "AUDUSD"],  # Dollar strength weakens majors
        "direct": ["USDJPY", "US10Y"]               # Dollar up with yields
    },
    "US10Y": {  # US 10-year yield
        "inverse": ["XAUUSD"],            # Rising yields pressure gold
        "direct": ["DXY"]                 # Higher yields support USD
    },
    "WTI": {  # Crude oil
        "direct": ["CADUSD"],             # CAD benefits from oil
        "inverse": ["USDJPY"]             # Oil shocks can weaken JPY
    }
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


# Reveal the relationship between correlated assets (e.g., gold and Nasdaq) to enhance trading decisions.
def get_asset_sentiment(asset_df, threshold=0.01, price_column=None):
    """
    asset_df: DataFrame with price values
    threshold: % change to trigger sentiment
    """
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


def get_relation_signal(primary_symbol, primary_df, correlated_df, relation="direct", threshold=0.01, price_column=None):
    corr_sent = get_asset_sentiment(correlated_df, threshold=threshold, price_column=price_column)
    if corr_sent == "neutral":
        return 0

    if relation == "inverse":
        return 1 if corr_sent == "bearish" else -1 if corr_sent == "bullish" else 0

    return 1 if corr_sent == "bullish" else -1 if corr_sent == "bearish" else 0

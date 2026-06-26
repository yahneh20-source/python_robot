# Reveal the relationship between correlated assets (e.g., gold and Nasdaq) to enhance trading decisions.
def get_asset_sentiment(asset_df, threshold=0.01):
    """
    asset_df: DataFrame with 'Close' prices
    threshold: % change to trigger sentiment
    """
    ret = asset_df['Close'].pct_change().iloc[-1]
    
    if ret > threshold:
        return "bullish"
    elif ret < -threshold:
        return "bearish"
    else:
        return "neutral"

def cross_asset_sentiment(primary_df, correlated_df):
    # Get sentiment of correlated asset (e.g., gold)
    corr_sent = get_asset_sentiment(correlated_df)
    
    # Map sentiment to primary asset (e.g., Nasdaq)
    if corr_sent == "bullish":
        return "bearish"   # gold bullish → Nasdaq bearish
    elif corr_sent == "bearish":
        return "bullish"   # gold bearish → Nasdaq bullish
    else:
        return "neutral"

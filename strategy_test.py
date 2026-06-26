import pandas as pd
import numpy as np
import talib
from ta.momentum import RSIIndicator
from ta.volatility import BollingerBands, AverageTrueRange
import ta
import logging


# Super trend with ai indicator!!
class SuperTrend:
    def __init__(self,df):
        self.df = df
    # ---------------------------
    # Helper functions
    # ---------------------------
    def atr(self, length=10):
        df = self.df
        high = df['high']
        low = df['low']
        close = df['close']

        tr = np.maximum(high - low,
            np.maximum(abs(high - close.shift(1)),
                        abs(low - close.shift(1))))
        
        return tr.rolling(length).mean()


    def ema(self, length=2):
        return self.df['close'].ewm(span=length, adjust=False).mean()


    # ---------------------------
    # K-means (3 clusters)
    # ---------------------------
    def kmeans_1d(self,data, max_iter=1000):
        data = np.array(data)

        # Quartile initialization
        centroids = np.percentile(data, [25, 50, 75])

        for _ in range(max_iter):
            clusters = {0: [], 1: [], 2: []}

            # Assign
            for val in data:
                idx = np.argmin(np.abs(val - centroids))
                clusters[idx].append(val)

            new_centroids = np.array([
                np.mean(clusters[i]) if clusters[i] else centroids[i]
                for i in range(3)
            ])

            if np.allclose(new_centroids, centroids):
                break

            centroids = new_centroids

        return clusters, centroids


    # ---------------------------
    # Main Signal Function
    # ---------------------------
    def supertrend_ai_signals(self,
                            atr_length=10,
                            min_mult=0.5,
                            max_mult=5,
                            step=0.5,
                            perf_alpha=10,
                            cluster_choice="Best"):

        df = self.df
        df['hl2'] = (df['high'] + df['low']) / 2
        df['atr'] = self.atr(atr_length)

        factors = np.arange(min_mult, max_mult + step, step)

        # Store performance per factor
        perf_data = []
        factor_map = []

        # ---------------------------
        # Multi-factor SuperTrend perf
        # ---------------------------
        for factor in factors:
            upper = df['hl2'] + df['atr'] * factor
            lower = df['hl2'] - df['atr'] * factor

            trend = np.zeros(len(df))
            output = np.zeros(len(df))
            perf = 0

            for i in range(1, len(df)):
                if df['close'].iloc[i] > upper.iloc[i-1]:
                    trend[i] = 1
                elif df['close'].iloc[i] < lower.iloc[i-1]:
                    trend[i] = 0
                else:
                    trend[i] = trend[i-1]

                if df['close'].iloc[i-1] < upper.iloc[i-1]:
                    upper.iloc[i] = min(upper.iloc[i], upper.iloc[i-1])

                if df['close'].iloc[i-1] > lower.iloc[i-1]:
                    lower.iloc[i] = max(lower.iloc[i], lower.iloc[i-1])

                output[i] = lower.iloc[i] if trend[i] == 1 else upper.iloc[i]

                diff = np.sign(df['close'].iloc[i-1] - output[i-1]) if i > 1 else 0

                perf += 2/(perf_alpha+1) * (
                    (df['close'].iloc[i] - df['close'].iloc[i-1]) * diff - perf
                )

            perf_data.append(perf)
            factor_map.append(factor)

        # ---------------------------
        # Clustering
        # ---------------------------
        clusters, centroids = self.kmeans_1d(perf_data)

        # Map cluster choice
        idx_map = {"Worst": 0, "Average": 1, "Best": 2}
        target_cluster = idx_map[cluster_choice]

        selected_factors = [
            factor_map[i] for i, val in enumerate(perf_data)
            if val in clusters[target_cluster]
        ]

        target_factor = np.mean(selected_factors) if selected_factors else min_mult

        # ---------------------------
        # Final SuperTrend
        # ---------------------------
        upper = df['hl2'] + df['atr'] * target_factor
        lower = df['hl2'] - df['atr'] * target_factor

        os = np.zeros(len(df))  # trend state
        ts = np.zeros(len(df))  # trailing stop

        for i in range(1, len(df)):
            if df['close'].iloc[i-1] < upper.iloc[i-1]:
                upper.iloc[i] = min(upper.iloc[i], upper.iloc[i-1])

            if df['close'].iloc[i-1] > lower.iloc[i-1]:
                lower.iloc[i] = max(lower.iloc[i], lower.iloc[i-1])

            if df['close'].iloc[i] > upper.iloc[i]:
                os[i] = 1
            elif df['close'].iloc[i] < lower.iloc[i]:
                os[i] = 0
            else:
                os[i] = os[i-1]

            ts[i] = lower.iloc[i] if os[i] == 1 else upper.iloc[i]

        df['trend'] = os
        df['trailing_stop'] = ts

        # ---------------------------
        # Signals
        # ---------------------------
        df['signal'] = 0
        df.loc[(df['trend'] == 1) & (df['trend'].shift(1) == 0), 'signal'] = 1   # BUY
        df.loc[(df['trend'] == 0) & (df['trend'].shift(1) == 1), 'signal'] = -1  # SELL

        return df


# OTHER INDICATORS 
class AlphaTtrend():
    def __init__(self,df):
        self.df = df
    # === INDICATORS ===
    def true_range(self,df):
        return pd.concat([
            df['high'] - df['low'],
            (df['high'] - df['close'].shift()).abs(),
            (df['low'] - df['close'].shift()).abs()
        ], axis=1).max(axis=1)


    def ema(self,series, length):
        return series.ewm(span=length, adjust=False).mean()


    def rsi(self,series, length=14):
        delta = series.diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)

        avg_gain = gain.rolling(length).mean()
        avg_loss = loss.rolling(length).mean().replace(0, np.nan)

        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))


    def mfi(self,df, length=10):
        tp = (df['high'] + df['low'] + df['close']) / 3
        mf = tp * df['tick_volume']

        pos = mf.where(tp > tp.shift(), 0).rolling(length).sum()
        neg = mf.where(tp < tp.shift(), 0).rolling(length).sum().replace(0, np.nan)

        ratio = pos / neg
        return 100 - (100 / (1 + ratio))


    def crossover(self,a, b):
        return (a > b) & (a.shift(1) <= b.shift(1))


    def crossunder(self,a, b):
        return (a < b) & (a.shift(1) >= b.shift(1))


    # === MAIN ===
    def alpha_trend(self,coeff=3.0, period=5, use_no_volume=False):
        df = self.df

        # --- ATR (EMA version) ---
        df['TR'] = self.true_range(df)
        df['ATR'] = self.ema(df['TR'], period)

        # --- Bands ---
        df['upT'] = df['low'] - df['ATR'] * coeff
        df['downT'] = df['high'] + df['ATR'] * coeff

        # --- Momentum filter ---
        if use_no_volume:
            cond = self.rsi(df['close'], period) >= 50
        else:
            cond = self.mfi(df, period) >= 50

        # --- AlphaTrend ---
        alpha = np.zeros(len(df))
        alpha[0] = df['close'].iloc[0]  # better initialization

        for i in range(1, len(df)):
            prev = alpha[i-1]

            if cond.iloc[i]:
                alpha[i] = max(prev, df['upT'].iloc[i])
            else:
                alpha[i] = min(prev, df['downT'].iloc[i])

        df['AlphaTrend'] = alpha
        df['AlphaTrend_2'] = df['AlphaTrend'].shift(2)

        # === RAW SIGNALS ===
        df['buy_raw'] = self.crossover(df['AlphaTrend'], df['AlphaTrend_2'])
        df['sell_raw'] = self.crossunder(df['AlphaTrend'], df['AlphaTrend_2'])

        # === TREND FILTER ===
        df['trend'] = np.where(df['AlphaTrend'] > df['AlphaTrend_2'], 1, -1)

        # === CONFIRMATION ===
        df['buy'] = df['buy_raw'] & (df['close'] > df['AlphaTrend'])
        df['sell'] = df['sell_raw'] & (df['close'] < df['AlphaTrend'])

        # === FINAL SIGNAL ===
        signal = np.zeros(len(df))

        for i in range(len(df)):
            if df['buy'].iloc[i]:
                signal[i] = 1
            elif df['sell'].iloc[i]:
                signal[i] = -1

        df['signal'] = signal

        return df


# Market structure
class MarketStructure:
    def __init__(self,df):
        self.df = df
    def market_structure_break(self,zigzag_len=9, fib_factor=0.33):
        df = self.df

        high = df['high'].values
        low = df['low'].values
        open_ = df['open'].values
        close = df['close'].values

        n = len(df)

        # === STORAGE ===
        high_points, high_idx = [], []
        low_points, low_idx = [], []

        bu_ob_boxes, be_ob_boxes = [], []
        bu_bb_boxes, be_bb_boxes = [], []

        trend = 1
        market = 1

        trend_arr, market_arr = [], []
        signal = np.zeros(n)  # 1 = buy, -1 = sell

        # === HELPERS ===
        def highest(arr, i, length):
            start = max(0, i - length + 1)
            return np.max(arr[start:i+1]), start + np.argmax(arr[start:i+1])

        def lowest(arr, i, length):
            start = max(0, i - length + 1)
            return np.min(arr[start:i+1]), start + np.argmin(arr[start:i+1])

        # === MAIN LOOP ===
        for i in range(n):

            # --- ZigZag direction ---
            h_val, _ = highest(high, i, zigzag_len)
            l_val, _ = lowest(low, i, zigzag_len)

            to_up = high[i] >= h_val
            to_down = low[i] <= l_val

            prev_trend = trend

            if trend == 1 and to_down:
                trend = -1
            elif trend == -1 and to_up:
                trend = 1

            # --- Swing detection ---
            if i > 0 and prev_trend != trend:
                if trend == 1:
                    val, idx = lowest(low, i, zigzag_len)
                    low_points.append(val)
                    low_idx.append(idx)
                else:
                    val, idx = highest(high, i, zigzag_len)
                    high_points.append(val)
                    high_idx.append(idx)

            # Need structure
            if len(high_points) < 2 or len(low_points) < 2:
                trend_arr.append(trend)
                market_arr.append(market)
                continue

            h0, h1 = high_points[-1], high_points[-2]
            h0i, h1i = high_idx[-1], high_idx[-2]

            l0, l1 = low_points[-1], low_points[-2]
            l0i, l1i = low_idx[-1], low_idx[-2]

            prev_market = market

            # === MARKET STRUCTURE BREAK ===
            if market == 1:
                if l0 < l1 and l0 < l1 - abs(h0 - l1) * fib_factor:
                    market = -1
            else:
                if h0 > h1 and h0 > h1 + abs(h1 - l0) * fib_factor:
                    market = 1

            # === ORDER BLOCK DETECTION ===
            if prev_market != market:

                if market == 1:
                    start, end = sorted([h1i, l0i])
                    for j in range(start, min(i, end)):
                        if open_[j] > close[j]:  # bearish candle
                            bu_ob_boxes.append({
                                "top": high[j],
                                "bottom": low[j],
                                "start": j
                            })

                else:
                    start, end = sorted([l1i, h0i])
                    for j in range(start, min(i, end)):
                        if open_[j] < close[j]:  # bullish candle
                            be_ob_boxes.append({
                                "top": high[j],
                                "bottom": low[j],
                                "start": j
                            })

            # === BOX MANAGEMENT + SIGNALS ===
            def process_boxes(boxes, bullish=True):
                active = []
                sig = 0

                for b in boxes:
                    # delete invalid
                    if bullish and close[i] < b["bottom"]:
                        continue
                    if not bullish and close[i] > b["top"]:
                        continue

                    # signal: price taps zone
                    if b["bottom"] <= close[i] <= b["top"]:
                        sig = 1 if bullish else -1

                    active.append(b)

                return active, sig

            bu_ob_boxes, sig_bu = process_boxes(bu_ob_boxes, True)
            be_ob_boxes, sig_be = process_boxes(be_ob_boxes, False)

            # combine signals (priority: structure shift)
            if prev_market != market:
                signal[i] = 1 if market == 1 else -1
            else:
                signal[i] = sig_bu + sig_be

            trend_arr.append(trend)
            market_arr.append(market)
        
        df['trend'] = trend_arr
        df['market'] = market_arr
        df['signal'] = signal

        return df, {
            "bu_ob": bu_ob_boxes,
            "be_ob": be_ob_boxes
        }

     
# Decision machine        
class SignalGenerator:
    def __init__(self, df: pd.DataFrame, symbol: str, spread:float, threshold: int = 0.6 ):
        self.df = df.copy()
        self.symbol = symbol
        self.spread = spread
        self.threshold = threshold

    # --- Core Signals ---
    def get_supertrend_signal(self):
        st = SuperTrend(self.df.copy())
        df_st = st.supertrend_ai_signals(cluster_choice="Best")
        sig = df_st['signal'].iloc[-1]
        return 0.7 if sig == 1 else -0.7 if sig == -1 else 0.0

    def get_alpha_trend_signal(self):
        df_at = AlphaTtrend(self.df.copy()).alpha_trend()
        sig = df_at['signal'].iloc[-1]
        return 0.6 if sig == 1 else -0.6 if sig == -1 else 0.0

    def get_market_structure_signal(self):
        df_ms, _ = MarketStructure(self.df.copy()).market_structure_break()
        sig = df_ms['signal'].iloc[-1]
        return 0.5 if sig == 1 else -0.5 if sig == -1 else 0.0
    # Other signals
    def vwap_signal(self):
        df = self.df
        tp = (df["high"] + df["low"] + df["close"]) / 3
        vwap = (
            (tp * df["tick_volume"]).cumsum()
            / df["tick_volume"].cumsum()
        )
        df["VWAP"] = vwap
        close = df["close"].iloc[-1]
        if close > vwap.iloc[-1]:
            return 1
        elif close < vwap.iloc[-1]:
            return -1
        return 0
    
    def ema_stack_signal(self):
        close = self.df["close"]
        ema20 = talib.EMA(close, 20)
        ema50 = talib.EMA(close, 50)
        ema200 = talib.EMA(close, 200)

        e20 = ema20.iloc[-1]
        e50 = ema50.iloc[-1]
        e200 = ema200.iloc[-1]
        
        if e20 > e50 > e200:
            return 1
        if e20 < e50 < e200:
            return -1
        return 0

    def macd_slope_signal(self):
        macd, signal, hist = talib.MACD(
            self.df["close"],
            fastperiod=12,
            slowperiod=26,
            signalperiod=9
        )
        if len(hist.dropna()) < 3:
            return 0

        h1 = hist.iloc[-1]
        h2 = hist.iloc[-2]
        h3 = hist.iloc[-3]
        if h1 > h2 > h3:
            return 1
        if h1 < h2 < h3:
            return -1
        return 0
    
    def rsi_signal(self):

        rsi = talib.RSI(
            self.df["close"],
            timeperiod=14
        )
        value = rsi.iloc[-1]
        if value > 55:
            return 1
        if value < 45:
            return -1
        return 0
    
    def volume_spike_signal(self):

        volume = self.df["tick_volume"]

        ma = volume.rolling(20).mean()

        if volume.iloc[-1] > ma.iloc[-1] * 1.5:
            return 1

        return 0
    
    def atr_expansion_signal(self):

        atr = talib.ATR(
            self.df["high"],
            self.df["low"],
            self.df["close"],
            timeperiod=14
        )

        atr_ma = atr.rolling(20).mean()

        if atr.iloc[-1] > atr_ma.iloc[-1]:
            return 1
        return 0
    
    def adx_signal(self):

        adx = talib.ADX(
            self.df["high"],
            self.df["low"],
            self.df["close"],
            timeperiod=14
        )

        if adx.iloc[-1] > 25:
            return 1
        return 0

    def fair_value_gap_signal(self):

        df = self.df

        if len(df) < 3:
            return 0

        # Bullish FVG
        if df["low"].iloc[-1] > df["high"].iloc[-3]:
            return 1

        # Bearish FVG
        if df["high"].iloc[-1] < df["low"].iloc[-3]:
            return -1

        return 0

    def liquidity_sweep_signal(self):
        df = self.df

        if len(df) < 25:
            return 0

        rolling_high = df["high"].rolling(20).max()
        rolling_low = df["low"].rolling(20).min()

        # Bullish sweep
        if (
            df["low"].iloc[-2]
            < rolling_low.iloc[-3]
            and df["close"].iloc[-1]
            > df["low"].iloc[-2]
        ):
            return 1

        # Bearish sweep
        if (
            df["high"].iloc[-2]
            > rolling_high.iloc[-3]
            and df["close"].iloc[-1]
            < df["high"].iloc[-2]
        ):
            return -1
        return 0
    
    def bollinger_squeeze_signal(self):
        bb = BollingerBands(
            self.df["close"],
            window=20,
            window_dev=2
        )

        upper = bb.bollinger_hband()
        lower = bb.bollinger_lband()

        width = upper - lower

        width_ma = width.rolling(50).mean()

        close = self.df["close"]

        squeeze = width.iloc[-1] < width_ma.iloc[-1]

        if not squeeze:
            return 0

        if close.iloc[-1] > upper.iloc[-1]:
            return 1

        if close.iloc[-1] < lower.iloc[-1]:
            return -1

        return 0

    # --- Filters ---
    def regime_filter(self,prob):
        # Example: ADX > 25 = trending regime
        adx = talib.ADX(self.df['high'], self.df['low'], self.df['close'], timeperiod=14)
        if adx.iloc[-1] < 20:  # relaxed threshold
            prob *= 0.7  # reduce confidence instead of blocking
        return prob

    def spread_filter(self, prob, max_spread=3.0):
        if self.spread > max_spread:
            prob *= 0.8
        return prob

    def slippage_filter(self, prob, expected_price, actual_price, max_slippage=1.0):
        slippage = abs(actual_price - expected_price)
        if slippage > max_slippage:
            prob *= 0.75
        return prob

    # --- Decision Engine ---
    def generate_signal(self,logs):
        # Weights
        weights = {
            "vwap": 0.8,
            "ema": 0.9,
            "macd": 0.6,
            "rsi": 0.4,
            "volume": 0.7,
            "atr": 0.8,
            "bb": 0.7,
            "liquidity": 1.0,
            "fvg": 0.8,
            "adx": 0.5,
            'st':0.8,
            'at':0.6,
            'ms':1.0,
        }
        signals = {
            "vwap": self.vwap_signal(),
            "ema": self.ema_stack_signal(),
            "macd": self.macd_slope_signal(),
            "rsi": self.rsi_signal(),
            "volume": self.volume_spike_signal(),
            "atr": self.atr_expansion_signal(),
            "bb": self.bollinger_squeeze_signal(),
            "liquidity": self.liquidity_sweep_signal(),
            "fvg": self.fair_value_gap_signal(),
            "adx": self.adx_signal(),
            'st': self.get_supertrend_signal(),
            'at':self.get_alpha_trend_signal(),
            'ms':self.get_market_structure_signal(),
        }
        score = 0
        # Step 1: Collect raw signals
        for key in signals:
            score += signals[key] * weights[key]
        
        
        max_score = sum(weights.values())

        probability = abs(score) / max_score

         # Step 2: Apply filters as confidence adjustments
        prob = abs(score)
        print("Raw score:", score)
        prob = self.regime_filter(prob)
        print("After regime:", prob)

        prob = self.spread_filter(prob)
        print("After spread:", prob)

        # Step 3: Final decision
        if prob >= self.threshold:
            signal = -1 if score < 0 else 1
        else:
            signal = 0  # no trade

        logs["trades"].info(f"Prob={prob:.2f}, Final signal={signal} for {self.symbol}")
        return signal


# ============================================================
# LOGGER
# ============================================================
class BacktestLogger:
    def __init__(
        self,
        name="backtest",
        logfile="backtest.log",
        console=True
    ):
        self.logger = logging.getLogger(name)

        if self.logger.handlers:
            return

        self.logger.setLevel(logging.INFO)

        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(message)s"
        )

        file_handler = logging.FileHandler(logfile)
        file_handler.setFormatter(formatter)

        self.logger.addHandler(file_handler)

        if console:
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(formatter)
            self.logger.addHandler(console_handler)

    def info(self, msg):
        self.logger.info(msg)

    def warning(self, msg):
        self.logger.warning(msg)

    def error(self, msg):
        self.logger.error(msg)


# ============================================================
# TRADE
# ============================================================
class Trade:

    def __init__(
        self,
        side,
        entry_time,
        entry_price
    ):
        self.side = side
        self.entry_time = entry_time
        self.entry_price = entry_price

        self.exit_time = None
        self.exit_price = None

        self.pnl = 0


# ============================================================
# BACKTESTER
# ============================================================

class Backtester:

    def __init__(
        self,
        csv_file,
        initial_balance=10000,
        lot_size=100000,
        spread=0.0002,
        threshold=0.6,
        warmup_bars=250
    ):

        self.csv_file = csv_file
        self.initial_balance = initial_balance
        self.balance = initial_balance

        self.lot_size = lot_size
        self.spread = spread
        self.threshold = threshold
        self.warmup_bars = warmup_bars

        self.trades = []

    def load_data(self):

        df = pd.read_csv(self.csv_file)

        # rename if necessary
        cols = [c.lower() for c in df.columns]
        df.columns = cols

        if "time" in df.columns:
            df["time"] = pd.to_datetime(df["time"])

        return df

    def calculate_pnl(
        self,
        side,
        entry,
        exit_
    ):

        if side == "BUY":
            return (
                (exit_ - entry)
                * self.lot_size
            )

        return (
            (entry - exit_)
            * self.lot_size
        )

    def run(self):

        df = self.load_data()

        logger = {
            "trades": DummyLogger()
        }

        open_trade = None

        equity_curve = []

        for i in range(
            self.warmup_bars,
            len(df)
        ):

            history = df.iloc[:i].copy()

            engine = SignalGenerator(
                history,
                symbol="BACKTEST",
                spread=self.spread,
                threshold=self.threshold
            )

            signal = engine.generate_signal(
                logger
            )

            bar = df.iloc[i]

            entry_price = bar["open"]

            # ====================================
            # ENTRY
            # ====================================

            if open_trade is None:

                if signal == 1:

                    open_trade = Trade(
                        side="BUY",
                        entry_time=bar["time"],
                        entry_price=entry_price
                    )

                elif signal == -1:

                    open_trade = Trade(
                        side="SELL",
                        entry_time=bar["time"],
                        entry_price=entry_price
                    )

            # ====================================
            # EXIT / REVERSAL
            # ====================================

            else:

                reverse_buy = (
                    open_trade.side == "SELL"
                    and signal == 1
                )

                reverse_sell = (
                    open_trade.side == "BUY"
                    and signal == -1
                )

                if reverse_buy or reverse_sell:

                    exit_price = entry_price

                    pnl = self.calculate_pnl(
                        open_trade.side,
                        open_trade.entry_price,
                        exit_price
                    )

                    open_trade.exit_price = exit_price
                    open_trade.exit_time = bar["time"]
                    open_trade.pnl = pnl

                    self.balance += pnl

                    self.trades.append(
                        open_trade
                    )

                    if signal == 1:

                        open_trade = Trade(
                            side="BUY",
                            entry_time=bar["time"],
                            entry_price=entry_price
                        )

                    else:

                        open_trade = Trade(
                            side="SELL",
                            entry_time=bar["time"],
                            entry_price=entry_price
                        )

            equity_curve.append({
                "time": bar["time"],
                "equity": self.balance
            })

        # Close final trade
        if open_trade is not None:

            final_price = df["close"].iloc[-1]

            pnl = self.calculate_pnl(
                open_trade.side,
                open_trade.entry_price,
                final_price
            )

            open_trade.exit_price = final_price
            open_trade.exit_time = df["time"].iloc[-1]
            open_trade.pnl = pnl

            self.balance += pnl

            self.trades.append(
                open_trade
            )

        return (
            self.trade_dataframe(),
            pd.DataFrame(equity_curve)
        )

    def trade_dataframe(self):

        rows = []

        for t in self.trades:

            rows.append({
                "side": t.side,
                "entry_time": t.entry_time,
                "exit_time": t.exit_time,
                "entry_price": t.entry_price,
                "exit_price": t.exit_price,
                "pnl": t.pnl
            })

        return pd.DataFrame(rows)


# ============================================================
# METRICS
# ============================================================

def performance_report(trades):

    if len(trades) == 0:

        print("No trades.")
        return

    wins = trades[trades.pnl > 0]
    losses = trades[trades.pnl <= 0]

    total = len(trades)

    win_rate = (
        len(wins)
        / total
        * 100
    )

    gross_profit = wins.pnl.sum()

    gross_loss = abs(
        losses.pnl.sum()
    )

    profit_factor = (
        gross_profit / gross_loss
        if gross_loss > 0
        else np.inf
    )

    net_profit = trades.pnl.sum()

    avg_trade = trades.pnl.mean()

    print()
    print("=" * 50)
    print("BACKTEST RESULTS")
    print("=" * 50)

    print(f"Trades: {total}")
    print(f"Win Rate: {win_rate:.2f}%")
    print(f"Net Profit: {net_profit:.2f}")
    print(f"Profit Factor: {profit_factor:.2f}")
    print(f"Average Trade: {avg_trade:.2f}")
    print("=" * 50)


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    bt = Backtester(
        csv_file="EURUSD_H1.csv",
        initial_balance=10000,
        lot_size=100000,
        spread=0.0002,
        threshold=0.6,
        warmup_bars=250
    )

    trades, equity = bt.run()

    performance_report(trades)

    trades.to_csv(
        "trade_log.csv",
        index=False
    )

    equity.to_csv(
        "equity_curve.csv",
        index=False
    )

    print()
    print("Saved:")
    print("trade_log.csv")
    print("equity_curve.csv")

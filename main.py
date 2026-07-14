import MetaTrader5 as mt5
from datetime import datetime as dt, timedelta
import ta
import pandas as pd
import numpy as np
from helpers import (init, get_data, lot_size, open_order,
                     close_order, get_symbols, mod_order, 
                     check_drawdown, check_closed_drawdown,
                     check_time_volatility, check_profit_target)
import json
from indicators import SignalGenerator,SuperTrend
import time
import re
import sys
from pathlib import Path
from dotenv import load_dotenv
from logs import setup_logging
from news import collect_high_impact_news, has_high_impact_news_for_date, load_news_events


class Execution():
    try:
        with open("creds.json","r") as f:
            creds = json.load(f)
            creds = creds['tradingAccounts']
    except FileNotFoundError:
        print("Credentials file not found")
        sys.exit()

    logs = setup_logging()
    
    def trail_stops(self,volatility: pd.Series, atr_multiplier: float = 1.5):
        """
        Trail SL and TP using ATR/volatility.

        ```
        Parameters
        ----------
        volatility : pd.Series
            ATR or other volatility measure.

        atr_multiplier : float
            Multiplier applied to ATR for trailing distance.
        """

        try:

            positions = mt5.positions_get()

            if positions is None or len(positions) == 0:
                return

            atr = float(volatility.iloc[-1])

            if np.isnan(atr) or atr <= 0:
                return

            trail_distance = atr * atr_multiplier

            for pos in positions:

                try:

                    ticket = pos.ticket
                    symbol = pos.symbol
                    order_type = pos.type

                    entry = pos.price_open
                    current_sl = pos.sl
                    current_tp = pos.tp

                    if current_sl is None or current_sl == 0:
                        continue

                    tick = mt5.symbol_info_tick(symbol)

                    if tick is None:
                        continue

                    current_price = (
                        tick.bid
                        if order_type == mt5.ORDER_TYPE_BUY
                        else tick.ask
                    )

                    mt5.symbol_select(symbol, True)

                    # ==========================
                    # BUY POSITIONS
                    # ==========================
                    if order_type == mt5.ORDER_TYPE_BUY:

                        proposed_sl = current_price - trail_distance

                        # only move SL higher
                        if proposed_sl > current_sl:

                            shift = proposed_sl - current_sl

                            proposed_tp = (
                                current_tp + shift
                                if current_tp and current_tp > 0
                                else 0
                            )

                            result = mod_order(
                                ticket=ticket,
                                s=symbol,
                                new_sl=proposed_sl,
                                old_tp=proposed_tp,
                                logs=self.logs
                            )

                            self.logs["trades"].info(
                                f"{symbol} BUY TRAIL | "
                                f"Price={current_price:.2f} "
                                f"ATR={atr:.2f} "
                                f"SL={proposed_sl:.2f} "
                                f"TP={proposed_tp:.2f}"
                            )

                    # ==========================
                    # SELL POSITIONS
                    # ==========================
                    elif order_type == mt5.ORDER_TYPE_SELL:

                        proposed_sl = current_price + trail_distance

                        # only move SL lower
                        if proposed_sl < current_sl:

                            shift = current_sl - proposed_sl

                            proposed_tp = (
                                current_tp - shift
                                if current_tp and current_tp > 0
                                else 0
                            )

                            result = mod_order(
                                ticket=ticket,
                                s=symbol,
                                new_sl=proposed_sl,
                                old_tp=proposed_tp,
                                logs=self.logs
                            )

                            self.logs["trades"].info(
                                f"{symbol} SELL TRAIL | "
                                f"Price={current_price:.2f} "
                                f"ATR={atr:.2f} "
                                f"SL={proposed_sl:.2f} "
                                f"TP={proposed_tp:.2f}"
                            )

                except Exception as inner_e:

                    self.logs["errors"].error(
                        f"Trailing failed for ticket {ticket}: {inner_e}"
                    )

        except Exception as e:

            self.logs["errors"].error(
                f"trail_stops failed: {e} | MT5={mt5.last_error()}"
            )

    def signals(self,df:pd.DataFrame,s):
        # Generate hourly signals
        try:
            spread =   abs(mt5.symbol_info(s).ask -mt5.symbol_info(s).bid) 
        except Exception as e:
            self.logs['errors'].error("Having problem with mt5.symbol_info.")
            
        gen = SignalGenerator(df,symbol=s, spread=spread, threshold=0.6)
        
        signal= gen.generate_signal(self.logs)
        

        # # Latest hourly decision
        if signal == 1:
            return "buy"
        elif signal == -1:
            return "sell"
        else:
            return None       

    def get_pos(self,s):
        pos = mt5.positions_get(symbol=s)
        tickets = []
        if pos is None or len(pos) == 0:
            return None
        if len(pos) != 0:
            for p in pos:
                tickets.append((p.ticket,p.volume,p.profit,p.type,p.sl,p.tp,p.price_open,p.symbol))
            return tickets
        else:
            return None

    def profit_close(self):
        self.logs['system'].info("Now checking profits sir!!")
        balance = mt5.account_info()._asdict()["balance"]
        min_profit = balance * (1/100)
        try:
            positions = mt5.positions_get()
            if positions is None or len(positions) == 0:
                self.logs['system'].info("No open positions")
                return
            for p in positions:
                try:
                    ticket = p.ticket
                    symbol = p.symbol
                    volume = p.volume
                    profit = p.profit
                    order_type = p.type

                    # Only act on profitable trades
                    if profit > min_profit:
                        mt5.symbol_select(symbol, True)

                        res = close_order(
                            s=symbol,
                            lot=volume,
                            _type=order_type,
                            position=ticket,
                            logs=self.logs
                        )

                        self.logs['trades'].info(f"Closed {symbol} | Profit: {profit}")
                        self.logs['trades'].info("Profit secured sir.")
                        self.logs['trades'].info(res)

                    else:
                        self.logs['trades'].info(f"{symbol} still below target: {profit}")

                except Exception as inner_e:
                    self.logs['trades'].error(f"Error handling position {p.ticket}: ", inner_e)
                    self.logs['errors'].error(f"Error handling position {p.ticket}: ", inner_e)

        except Exception as e:
            self.logs['errors'].error("Something went wrong in profit_close!!", e, mt5.last_error())

    def close(self):
        try:
            positions = mt5.positions_get()
            if positions is None or len(positions) == 0:
                return
            for p in positions:
                try:
                    ticket = p.ticket
                    symbol = p.symbol
                    volume = p.volume
                    profit = p.profit
                    order_type = p.type

                    mt5.symbol_select(symbol, True)

                    res = close_order(
                        s=symbol,
                        lot=volume,
                        _type=order_type,
                        position=ticket,
                        logs=self.logs
                    )
                    self.logs['trades'].info(res)
                except Exception as inner_e:
                    self.logs['errors'].error(f"Error handling position {p.ticket}: ", inner_e)
                    self.logs['trades'].error(f"Error handling position {p.ticket}: ", inner_e)

        except Exception as e:
            self.logs['errors'].error("Something went wrong in close!!", e, mt5.last_error())

    def find_symbol(self,target, symbols):
        pattern = re.compile(rf"{target}[\w\.]*", re.IGNORECASE)
        best_match = None
        try:
            for s in symbols:
                if s.find(target) != -1:
                    return s  # first strong match
                elif pattern.search(s):
                    return s
        except TypeError as e:
            return target
    
    def is_candle_time(self,tf_minutes:int=15):
        now = dt.now()
        return now.minute % tf_minutes == 0 and now.second == 0

    def orders(self,sig:str,pos:list,s:str,lot:float,vol:pd.Series,bot:int=1,threshold:int=2):
        if pos is None: 
            if sig == 'buy':
                resp = open_order(buy=True,symbol=s,lot_size=lot,vol=vol,logs=self.logs)
                self.logs['trades'].info(f"I have sent the {sig} order and recieved the code {resp.retcode}, for bot: {bot}")
                if resp.retcode != mt5.TRADE_RETCODE_DONE:
                    self.logs['trades'].info(f"Order failed:{resp.comment}, for bot:{bot}")
            elif sig== 'sell':   
                resp = open_order(buy=False,symbol=s,lot_size=lot,vol=vol,logs=self.logs)
                self.logs['trades'].info(f"I have sent the {sig} order and recieved the code {resp.retcode}, for bot:{bot}")
                if resp.retcode != mt5.TRADE_RETCODE_DONE:
                    self.logs['trades'].info(f"Order failed:{resp.comment}, for bot:{bot}")
            else:
                self.logs['system'].info("A little slow today sir!")
        elif len(pos) < threshold:
            if sig == 'buy':
                resp = open_order(buy=True,symbol=s,lot_size=lot,vol=vol,logs=self.logs)
                self.logs['trades'].info(f"I have sent the {sig} order and recieved the code {resp.retcode}, for bot: {bot}")
                if resp.retcode != mt5.TRADE_RETCODE_DONE:
                    self.logs['trades'].info(f"Order failed:{resp.comment}, for bot:{bot}")
            elif sig == 'sell':
                resp = open_order(buy=False,symbol=s,lot_size=lot,vol=vol,logs=self.logs)
                self.logs['trades'].info(f"I have sent the {sig} order and recieved the code {resp.retcode}, for bot:{bot}")
                if resp.retcode != mt5.TRADE_RETCODE_DONE:
                    self.logs['trades'].info(f"Order failed:{resp.comment}, for bot:{bot}")
            else:
                self.logs['system'].info("A little slow today sir!")

    def time_frame(self,tf:str="15min"):
        # Time variables 
        tf_1 = mt5.TIMEFRAME_H1
        tf_15 = mt5.TIMEFRAME_M15
        tf_5 = mt5.TIMEFRAME_M5
        tf_d = mt5.TIMEFRAME_D1
        tf_30 = mt5.TIMEFRAME_M30
        
        if tf == "15min":
            return tf_15
        elif tf == "5min":
            return tf_5
        elif tf == "1hrs":
            return tf_1
        elif tf == "1day":
            return tf_d
        elif tf == "30min":
            return tf_30
                     
    def get_daily_news(self) -> pd.DataFrame:
        news_path = Path("news") / "high_impact_news.csv"
        news_df = load_news_events(news_path)
        if news_df.empty:
            news_df = collect_high_impact_news(output_path=news_path)
        return news_df

    def should_skip_trading_for_news(self, news_df: pd.DataFrame) -> bool:
        if news_df is None or news_df.empty:
            return False
        return has_high_impact_news_for_date(news_df, current_date=dt.now().date())

    def run(self,broker:str="XM3",symbol:str="US30",_tf:str="15min",bot:int=1):
        """
        Main function that runs the function calls and loop for automation.
        """
        # Logins 
        broker = self.creds[broker]
        
        
        # Initialization of mt5
        init(broker['login'], broker['server'], broker['password'], file_path= "C:/Program Files/MetaTrader 5/terminal64.exe",logs=self.logs)
        balance = mt5.account_info().balance
        
        threshold = 1 if balance <= 30 else 2 if balance <= 60 else 3 if balance <= 70 else 5
        
        # Getting list of all symbols from broker!!
        sy = get_symbols(logs=self.logs)
        try:
            s = self.find_symbol(symbol,sy)
        except ValueError:
            s = self.find_symbol("EURUSD",sy)
            self.logs["errors"].error(f"Couldn't find symbol using default symbol EURUSD in bot:{bot}")
            
        # Get timeframe
        tf = self.time_frame(_tf)
        try:
            tf_minutes = int(_tf.replace("min", "")) if "min" in _tf else 15
        except Exception as e:
            self.logs['errors'].error(f"This error occured: {e}")
        try:
            self.logs["system"].info("I have started sir.")
            news_df = self.get_daily_news()
            if not news_df.empty:
                self.logs["system"].info(f"Loaded {len(news_df)} high-impact news events")
                self.logs["system"].info(news_df[["time", "currency", "event", "impact", "date"]].head(5).to_string(index=False))

            if self.should_skip_trading_for_news(news_df):
                self.logs["system"].warning("High-impact news detected for today. Skipping trading for this day.")
                return

            t_to = dt.now()
            t_from = t_to - timedelta(50)               
            df = get_data(s=s,period=tf,t_from=t_from,t_to=t_to)
            while True:
                if self.is_candle_time(tf_minutes=15) or df is None or df.empty:
                    t_to = dt.now()
                    t_from = t_to - timedelta(50)               
                    df = get_data(s=s,period=tf,t_from=t_from,t_to=t_to)
                if df is None or df.empty:
                    time.sleep(1)
                    continue

                if not check_profit_target(
                    logs=self.logs,
                    starting_balance=balance,
                    target_profit_percent=100.0
                ):
                    self.close()
                    self.logs["system"].warning(
                        "Profit target reached. Stopping the bot."
                    )
                    break
                    
                sig = self.signals(df,s)
                vol = pd.Series(SuperTrend(df).atr())
                pos = self.get_pos(s)
                lot = lot_size(symbol=s,volatility=vol)
                
                # if not check_drawdown(logs=self.logs,max_dd_percent=20):
                #     # close all trades
                #     self.close()
                    # self.logs["system"].warning("Sleeping due to drawdown.....")
                    # time.sleep(60*30)  # sleep for 30 minutes
                    # continue
                
                self.orders(sig, pos, s, lot,vol, bot, threshold)
                if pos:   
                    try:
                        self.trail_stops(volatility=vol)
                    except Exception as e:
                        self.logs["errors"].error(f"Profit close failed: {e}")
                time.sleep(1)
                                                        
        except KeyboardInterrupt as e:
            self.logs["system"].info("Bot stopped by user.")
            mt5.shutdown()    

             
if __name__ == "__main__":
    # https://github.com/yahneh20-source/python_robot.git
    exec = Execution()
    exec.run(broker="XM3",symbol="US30",_tf="1hrs",bot=1)
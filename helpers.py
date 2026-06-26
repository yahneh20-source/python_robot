import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime as dt, timedelta
import datetime
import sqlite3
import time
import csv
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
MAGIC = 9986989

def init(login,server,password,file_path,logs):
    
    logs['system'].info(f"I am using the {server} broker sir I hope that is okay!!!!")
    try:
        init = mt5.initialize(
        path=file_path,
        login=int(login),
        server=server,
        password=password
        )
        if init:
            print("I'm in the network sir!!")
            print("Beginning trading in a few moments!")
        else:
            print(mt5.last_error())            
    except Exception as e:
        logs['errors'].error("Something went wrong with initialization.")

def get_data(s,period,t_from:datetime.datetime,t_to:datetime.datetime):
    
    data = mt5.copy_rates_range(s,period,t_from,t_to)
    df = pd.DataFrame(data)
    if df.empty:
        return
    else:
        df["time"] = pd.to_datetime(df["time"],errors="coerce")
        df.index = df['time']
        del df['time']
    return df                          

def get_symbols(logs):
    """
    Function to collect all available symbols in broker.
    returns: A list of all symbols provided by broker
    """
     # Get the symbols from broker
    try:
        symbols = mt5.symbols_get()
    except Exception as e:
        logs['errors'].error('Error getting symbols')
        
    if symbols is not None:
        sy = [] # Assign a new list var
        # Loop over list of all symbols
        for s in symbols:
            sy.append(s.name) # Append to the list
        return sy
    else:
        logs['errors'].error("Have a problem with symbols get function!")
        return 0

        
def lot_size(symbol: str, volatility:pd.Series,risk_percent: float = 0.01):
    """
    Calculate lot size dynamically for any symbol from any broker.
    - symbol: trading instrument (e.g., 'EURUSD', 'XAUUSD')
    - risk_percent: fraction of balance to risk (default 1%)
    - stop_distance_points: stop loss distance in points (default 100)
    """

    info = mt5.symbol_info(symbol)
    if info is None:
        time.sleep(5)
        info = mt5.symbol_info(symbol)
        
    atr_mult = 2.0
    atr_value = volatility.iloc[-1]
    balance = mt5.account_info().balance
    stop_distance_points = atr_value * atr_mult
    # Risk in account currency
    risk_amount = balance * risk_percent

    # Tick value and tick size from broker
    tick_value = info.trade_tick_value
    tick_size = info.trade_tick_size

    # Value per point (pip) for 1 lot
    point_value_per_lot = tick_value / tick_size

    # Risk per lot for given stop distance
    risk_per_lot = stop_distance_points * point_value_per_lot

    # Lot size = risk amount / risk per lot
    lot = risk_amount / risk_per_lot

    # Adjust to broker constraints
    min_lot = info.volume_min
    max_lot = info.volume_max
    step = info.volume_step

    # Round to nearest step
    lot = max(min_lot, min(max_lot, round(lot / step) * step))

    return lot

# def lot_size(s:str):
#     info = mt5.symbol_info(s)
#     balance = mt5.account_info().balance
    
#     tick_value = info.trade_tick_value
#     tick_size = info.trade_tick_size

#     risk_p = 0.01
#     stops = 100
#     if "XAUUSD" in s or "GOLD" in s:
#         pip_value = 0.001
#         stops = 100000                                                               
#     elif "USDJPY" in s:
#         pip_value = 0.01
#     else:
#         pip_value = 1 
#     min_lot = info.volume_min
#     max_volume = info.volume_max                                                                                                                                                                                   
#     risk_amount = risk_p*balance
#     lot_size = risk_amount/(stops*pip_value)
#     lot_size=round(lot_size, 2)
#     return max(lot_size,min_lot) if lot_size < max_volume else max_volume


def calculate_tp_sl(symbol: str, vol, atr_mult: float = 2.0, tp_mult: float = 3.0, direction: int = 1):
    """
    Calculate Stop Loss (SL) and Take Profit (TP) using ATR-based distances.
    - symbol: instrument name (e.g., 'EURUSD', 'XAUUSD')
    - df: OHLCV dataframe
    - atr_mult: multiplier for stop loss distance
    - tp_mult: multiplier for take profit distance
    - direction: 1 for BUY, -1 for SELL
    """

    # --- ATR Calculation ---
    atr_value = vol.iloc[-1]
    stop_distance_points = atr_value * atr_mult

    # --- Current Price ---
    tick = mt5.symbol_info_tick(symbol)
    if tick is None:
        time.sleep(5)
        tick = mt5.symbol_info_tick(symbol)
        
    current_price = tick.ask if direction == 1 else tick.bid

    # --- SL & TP ---
    if direction == 1:  # BUY
        sl = current_price - stop_distance_points
        tp = current_price + (stop_distance_points * tp_mult)
    else:  # SELL
        sl = current_price + stop_distance_points
        tp = current_price - (stop_distance_points * tp_mult)

    return (sl,tp)


def open_order(buy:bool, symbol:str, lot_size:float, vol,logs):
    price = mt5.symbol_info(symbol).ask if buy else mt5.symbol_info(symbol).bid
    sl, tp = calculate_tp_sl(symbol,vol,direction = 1 if buy else -1)
    req = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": symbol,
        "volume": lot_size,
        "type": mt5.ORDER_TYPE_BUY if buy else mt5.ORDER_TYPE_SELL ,
        "price": price,
        "sl": sl,
        "tp": tp,
        "deviation": 20,
        "magic":MAGIC ,
        "comment": "sent by python",
        "type_time": mt5.ORDER_TIME_GTC, # good till cancelled
        "type_filling": mt5.ORDER_FILLING_IOC,
    }
    try:
        resp = mt5.order_send(req)
        return resp
    except Exception as e:
        logs['errors'].error("Error opening order.")
        return None


def close_order(s,lot,_type,position,logs):
    req = {
    "action": mt5.TRADE_ACTION_DEAL,
    "symbol": s,
    "volume": lot,
    "type": mt5.ORDER_TYPE_SELL if _type == mt5.ORDER_TYPE_BUY else mt5.ORDER_TYPE_BUY,
    "position": position,
    "price": mt5.symbol_info(s).bid if _type == mt5.ORDER_TYPE_BUY else mt5.symbol_info(s).ask,
    "deviation": 20,
    "magic": MAGIC,
    "comment": "python script close",
    "type_time": mt5.ORDER_TIME_GTC,
    "type_filling": mt5.ORDER_FILLING_IOC,
    }  
    try:
        resp = mt5.order_send(req)
        return resp
    except Exception as e:
        logs['errors'].error("Error closing order.")
        return None                                                                                        


def mod_order(ticket:int,s,new_sl,old_tp,logs):
    req ={
    "action": mt5.TRADE_ACTION_SLTP,
    "position": ticket,
    "sl": new_sl,
    "tp": old_tp,
    "symbol": s,
    "magic": MAGIC,
    "comment": "Modified via Python MT5 API",
    }
    try:
        resp = mt5.order_send(req)
        return resp
    except Exception as e:
        logs['errors'].error("Error modifying order.")
        return None
        
    
def check_drawdown(logs,max_dd_percent=30):
    """
    Function that checks floating loss (unrealized) on account, verify if it is more or less than X% then shuts down the bot.
    params: max_dd_percent -> value for percentage we want to lose
    """
    acc = mt5.account_info()
    if acc is None:
        return False

    balance = acc.balance
    equity = acc.equity

    dd = ((balance - equity) / balance) * 100

    logs['trades'].info(f"Drawdown: {dd:.2f}%")

    if dd >= max_dd_percent:
        logs['trades'].info("Max drawdown reached. Stopping trading.")
        return False

    return True


def check_profit_target(logs, starting_balance, target_profit_percent=100.0):
    """
    Stops the bot once account profit reaches the target percent.

    Parameters
    ----------
    logs : dict
        Logger dictionary with trade/system handlers.
    starting_balance : float
        The balance used as the baseline for profit calculation.
    target_profit_percent : float
        Profit target in percent (default: 100 for 100%+ profit).
    """
    acc = mt5.account_info()
    if acc is None:
        return True

    if starting_balance <= 0:
        return True

    equity = acc.equity
    profit_pct = ((equity - starting_balance) / starting_balance) * 100

    logs['system'].info(
        f"Profit check: current={equity:.2f}, baseline={starting_balance:.2f}, "
        f"profit={profit_pct:.2f}%"
    )

    if profit_pct >= target_profit_percent:
        logs['system'].info(
            f"Profit target reached ({profit_pct:.2f}% >= {target_profit_percent:.2f}%). "
            "Stopping bot."
        )
        return False

    return True


def check_closed_drawdown(logs,max_dd_percent:int=10, days:int=15):
    """
    Checks drawdown based ONLY on closed trades over a period.
    """

    end = dt.now()
    start = end - timedelta(days=days)

    deals = mt5.history_deals_get(start, end)

    if deals is None or len(deals) == 0:
        logs['system'].info("No deal history found")
        return True

    # Sort deals by time
    deals = sorted(deals, key=lambda x: x.time)

    balance = mt5.account_info().balance
    peak = balance
    max_dd = 0

    running_balance = balance
    deal['time'] = pd.to_datetime(deal['time'])

    for deal in deals:
        if deal.time.dt.date == datetime.datetime.today().date():
            # Only count closed trade profit/loss
            running_balance += deal.profit

        if running_balance > peak:
            peak = running_balance

        dd = ((peak - running_balance) / peak) * 100

        if dd > max_dd:
            max_dd = dd

    logs['system'].info(f"Closed-trade drawdown: {max_dd:.2f}%")

    if max_dd >= max_dd_percent:
        logs['system'].info("Max closed drawdown reached. Stopping trading.")
        return False

    return True


def check_time_volatility(volatility:float,logs):
    try:
        volatility = volatility.iloc[-1]
    except ValueError:
        logs['errors'].error(' error getting volatility')
    except Exception as e:
        logs['errors'].error(' error getting volatility')
         
    start = datetime.time(12).hour
    end = datetime.time(21).hour
    vol = True if volatility < 80 and volatility > 24 else False
    now_hr = dt.now().time().hour
    if (now_hr > start) and (now_hr < end) and vol:
        return True
    else:
        return False


# Trade journal
def init_trade_db(db_path="trades.db"):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT,
            direction TEXT,
            lot REAL,
            entry REAL,
            stop_loss REAL,
            take_profit REAL,
            profit REAL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def store_trade(symbol, direction, lot, entry, sl, tp, profit=0.0, db_path="trades.db"):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO trades (symbol, direction, lot, entry, stop_loss, take_profit, profit)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (symbol, direction, lot, entry, sl, tp, profit))
    conn.commit()
    conn.close()

# Session filtering 
# Must trade differently on asian session than new york.
def session_filter():
    now = dt.datetime.utcnow()
    hour = now.hour
    london = range(7, 16)   # 07:00–16:00 UTC
    newyork = range(12, 21) # 12:00–21:00 UTC
    return hour in london or hour in newyork

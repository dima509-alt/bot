import os
from datetime import datetime, timedelta

import requests
import vk_api

# ---------- ДАННЫЕ ----------

VK_TOKEN = os.environ["VK_TOKEN"]
VK_USER_ID = 536058462

TICKERS = ["TOPS", "PRMD"]
SHORT_WINDOW = 20
LONG_WINDOW = 50

# ---------- ОТПРАВКА В ВК ----------

vk_session = vk_api.VkApi(token=VK_TOKEN)
vk = vk_session.get_api()

def send_vk(text):
    vk.messages.send(user_id=VK_USER_ID, message=text, random_id=0)

# ---------- ЦЕНЫ С МОСБИРЖИ ----------

def get_closes(ticker):
    url = "https://iss.moex.com/iss/engines/stock/markets/shares/boards/{b}/securities/{t}/candles.json"
    frm = (datetime.now() - timedelta(days=500)).strftime("%Y-%m-%d")
    for board in ("TQBR", "TQTF"):
        try:
            r = requests.get(url.format(b=board, t=ticker),
                             params={"interval": 24, "from": frm, "iss.meta": "off"},
                             timeout=30)
            r.raise_for_status()
            data = r.json()["candles"]
            i = data["columns"].index("close")
            rows = data["data"]
            if rows:
                return [row[i] for row in rows]
        except Exception:
            continue
    return []

# ---------- СИГНАЛЫ ----------

def check_ticker(ticker):
    closes = get_closes(ticker)
    if len(closes) < LONG_WINDOW + 1:
        print(f"[{ticker}] мало данных ({len(closes)} дней)")
        return None

    def sma_long(offset):
        return sum(closes[len(closes) - LONG_WINDOW - offset : len(closes) - offset]) / LONG_WINDOW

    def sma_short(offset):
        return sum(closes[len(closes) - SHORT_WINDOW - offset : len(closes) - offset]) / SHORT_WINDOW

    price = float(closes[-1])
    signal = "buy" if sma_short(0) > sma_long(0) else "sell"
    prev = "buy" if sma_short(1) > sma_long(1) else "sell"

    if signal != prev:
        action = "ПОКУПАТЬ" if signal == "buy" else "ПРОДАВАТЬ"
        return f"{datetime.now():%d.%m %H:%M} | {ticker} | цена {price:.2f} | СИГНАЛ: {action}"
    return None

# ---------- ЗАПУСК ----------

for ticker in TICKERS:
    try:
        msg = check_ticker(ticker)
        if msg:
            send_vk(msg)
            print("ОТПРАВЛЕНО:", msg)
        else:
            print(f"[{ticker}] цены получены, сигнала нет")
    except Exception as e:
        print(f"[{ticker}] ошибка: {e}")

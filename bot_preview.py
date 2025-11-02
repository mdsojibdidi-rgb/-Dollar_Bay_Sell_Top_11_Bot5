#!/usr/bin/env python3
# Preview Telegram Bot script for "Start Exchange" UI (matches provided image flow)
# This is a review preview: shows SEND -> RECEIVE flow, auto-display of rate & minimum,
# asks for amount and calculates receive amount. Rates are loaded from rates.json.
#
# Edit rates.json to insert the exact BUY/SELL rates and minimums from your old script.
#
# NOTE: This preview is intended for review. Once approved, I can install it as bot.py
# in your project and connect to GitHub / deploy targets you prefer.

import telebot
from telebot import types
import json, os, sqlite3, datetime

# -------- CONFIG --------
BOT_TOKEN = "REPLACE_WITH_YOUR_BOT_TOKEN"
ADMIN_ID = 6528673687

# Payment accounts (edit)
PAYEER_ID = "P1121378422"
BKASH = "01792361739"
NAGAD = "01314161915"

# Files
DB_PATH = "sojibex_preview.db"
RATES_FILE = "rates.json"   # place your rates here (see rates.json example created alongside)

# Default methods (order matches your design image)
METHODS = [
    {"id":"payeer_usd","label":"Payeer USD"},
    {"id":"payeer_rub","label":"Payeer RUB"},
    {"id":"bkash_bdt","label":"বিকাশ BDT"},
    {"id":"nagad_bdt","label":"নগদ BDT"}
]

# -------- Helpers --------
bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

def load_rates():
    # rates.json structure (example):
    # {
    #   "payeer_usd": {"to_bkash": 118.0, "to_nagad": 120.0, "min": 2},
    #   "payeer_rub": {"to_bkash": 1.3, "to_nagad": 1.35, "min": 150}
    # }
    if os.path.exists(RATES_FILE):
        with open(RATES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    # fallback placeholders
    return {
        "payeer_usd": {"to_bkash": 118.0, "to_nagad": 120.0, "min": 2},
        "payeer_rub": {"to_bkash": 1.3, "to_nagad": 1.35, "min": 150}
    }

RATES = load_rates()

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    uid INTEGER,
                    send_method TEXT,
                    receive_method TEXT,
                    send_amount REAL,
                    recv_amount REAL,
                    rate REAL,
                    status TEXT,
                    created_at TEXT
                )""")
    conn.commit()
    conn.close()

def format_method(mid):
    for m in METHODS:
        if m["id"]==mid: return m["label"]
    return mid

# -------- Bot Flow --------
@bot.message_handler(commands=['start'])
def on_start(m):
    uid = m.chat.id
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("Start Exchange", callback_data="start_exchange"))
    bot.send_message(uid, "<b>Start Exchange</b>\n\n🔼 SEND\n⬇️ RECEIVE\n\nClick Start to begin.", reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data=="start_exchange")
def cb_start(c):
    uid = c.message.chat.id
    # Show SEND options (4 methods) matching image styling (text-only in Telegram)
    markup = types.InlineKeyboardMarkup(row_width=2)
    for m in METHODS:
        markup.add(types.InlineKeyboardButton(m["label"], callback_data=f"send|{m['id']}"))
    bot.edit_message_text("🔼 <b>SEND</b>\n\nSelect method to SEND:", chat_id=uid, message_id=c.message.message_id, reply_markup=markup, parse_mode="HTML")

@bot.callback_query_handler(func=lambda c: c.data.startswith("send|"))
def cb_send(c):
    uid = c.message.chat.id
    _, send_id = c.data.split("|",1)
    # save send selection in temp file
    tmp = f"state_{uid}.json"
    state = {"send": send_id}
    with open(tmp,"w",encoding="utf-8") as f:
        json.dump(state,f)
    # show RECEIVE options
    markup = types.InlineKeyboardMarkup(row_width=2)
    for m in METHODS:
        markup.add(types.InlineKeyboardButton(m["label"], callback_data=f"receive|{m['id']}"))
    bot.edit_message_text(f"Selected SEND: <b>{format_method(send_id)}</b>\n\n⬇️ Select RECEIVE method:", chat_id=uid, message_id=c.message.message_id, reply_markup=markup, parse_mode="HTML")

@bot.callback_query_handler(func=lambda c: c.data.startswith("receive|"))
def cb_receive(c):
    uid = c.message.chat.id
    _, recv_id = c.data.split("|",1)
    tmp = f"state_{uid}.json"
    if not os.path.exists(tmp):
        bot.answer_callback_query(c.id, "Send method missing — start again.")
        return
    state = json.load(open(tmp,"r",encoding="utf-8"))
    send_id = state.get("send")
    # determine rate and min based on pair
    rate = None; minimum = None
    if send_id in RATES:
        rinfo = RATES[send_id]
        if recv_id=="bkash_bdt":
            rate = rinfo.get("to_bkash") or rinfo.get("to_bkash_bdt")
        elif recv_id=="nagad_bdt":
            rate = rinfo.get("to_nagad") or rinfo.get("to_nagad_bdt")
        else:
            rate = rinfo.get("to_bkash")
        minimum = rinfo.get("min",0)
    if rate is None:
        text = ("Pair selected:\n"
                f"SEND: <b>{format_method(send_id)}</b>\nRECEIVE: <b>{format_method(recv_id)}</b>\n\n"
                "Sorry, rate not configured for this pair. অ্যাডমিনের সাথে যোগাযোগ করুন।")
        bot.edit_message_text(text, chat_id=uid, message_id=c.message.message_id, parse_mode="HTML")
        return
    state.update({"receive": recv_id, "rate": rate, "min": minimum})
    with open(tmp,"w",encoding="utf-8") as f:
        json.dump(state,f)
    text = (f"SEND: <b>{format_method(send_id)}</b>\nRECEIVE: <b>{format_method(recv_id)}</b>\n\n"
            f"Rate: <b>1 {format_method(send_id).split()[-1]} = {rate} BDT</b>\n"
            f"Minimum: <b>{minimum} {format_method(send_id).split()[-1]}</b>\n\n"
            "এখন আপনি কত পাঠাবেন? কেবল সংখ্যাটি লিখুন (সংখ্যা শুধুমাত্র)।\n\n"
            "উদাহরণ: 10\n")
    bot.edit_message_text(text, chat_id=uid, message_id=c.message.message_id, parse_mode="HTML")

@bot.message_handler(func=lambda m: os.path.exists(f"state_{m.chat.id}.json"))
def handle_amount(m):
    uid = m.chat.id
    tmp = f"state_{uid}.json"
    state = json.load(open(tmp,"r",encoding="utf-8"))
    if "receive" not in state:
        bot.reply_to(m, "পুরো flow শুরু করুন: /start -> Start Exchange")
        return
    send_id = state["send"]
    recv_id = state["receive"]
    rate = float(state.get("rate",0))
    minimum = float(state.get("min",0))
    try:
        send_amt = float(m.text.strip())
    except:
        bot.reply_to(m, "অনুগ্রহ করে একটি বৈধ সংখ্যা লিখুন, যেমন: 10")
        return
    if send_amt < minimum:
        bot.reply_to(m, f"মিনিমাম {minimum} প্রয়োজন। আপনি {send_amt} দিয়েছেন।")
        return
    recv_amt = send_amt * rate
    pay_instr = ""
    if send_id=="bkash_bdt":
        pay_instr = f"Send {send_amt} BDT to বিকাশ নম্বর: {BKASH}\nREF: ORDER_TEMP"
    elif send_id=="nagad_bdt":
        pay_instr = f"Send {send_amt} BDT to নগদ নম্বর: {NAGAD}\nREF: ORDER_TEMP"
    elif send_id.startswith("payeer"):
        pay_instr = f"Send {send_amt} via Payeer to: {PAYEER_ID}\nREF: ORDER_TEMP"
    else:
        pay_instr = "Payment instructions unavailable."
    text = (f"✅ <b>Order Summary</b>\n\n"
            f"SEND: <b>{format_method(send_id)}</b>\n"
            f"RECEIVE: <b>{format_method(recv_id)}</b>\n"
            f"You send: <b>{send_amt}</b>\n"
            f"You will receive: <b>{recv_amt:.2f} BDT</b>\n\n"
            f"Payment instructions:\n{pay_instr}\n\n"
            "পেমেন্ট করে TXID/স্ক্রিনশট এখানে পাঠান। অ্যাডমিন আপনার অর্ডার চেক করে কনফার্ম করবেন।")
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER, send_method TEXT, receive_method TEXT, send_amount REAL, recv_amount REAL, rate REAL, status TEXT, created_at TEXT)')
    c.execute("INSERT INTO orders (uid, send_method, receive_method, send_amount, recv_amount, rate, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (uid, send_id, recv_id, send_amt, recv_amt, rate, "pending", datetime.datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()
    bot.send_message(uid, text, parse_mode="HTML")
    os.remove(tmp)

@bot.message_handler(commands=['rates'])
def cmd_rates(m):
    txt = "<b>Current rates</b>\n"
    for k,v in RATES.items():
        txt += f"{k}: {v}\n"
    bot.reply_to(m, txt, parse_mode="HTML")

@bot.message_handler(commands=['help','support'])
def cmd_help(m):
    bot.reply_to(m, "Support: Contact the admin or use /referral for referral info.")

@bot.message_handler(commands=['referral'])
def cmd_referral(m):
    bot.reply_to(m, "Referral program: set in admin panel. Example: 1% per successful referral.")

if __name__ == '__main__':
    init_db()
    print("Preview bot starting (not connected to GitHub). Edit BOT_TOKEN and rates.json before running.")
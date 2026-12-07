import os
import time
import threading
import requests
import telebot
from telebot.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    WebAppInfo,
)

BOT_TOKEN = (
    os.environ.get("BOT_TOKEN", "9024782426:AAH_-2atxvUXsaxjFd7D1SVPZQZThzy3LUI")
    .strip()
    .replace(" ", "")
)
WEBAPP_URL = os.environ.get("WEBAPP_URL", "https://rechebingo.github.io/RecheBingo/").strip()
DB_URL = os.environ.get("DB_URL", "https://reche-bingo-default-rtdb.firebaseio.com").rstrip("/")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "7253155766"))

TELEBIRR_PHONE = "0931449126"
TELEBIRR_NAME = "Demeke Neguse"
CBE_ACCOUNT = "1000244697791"
CBE_NAME = "Demeke Neguse"
GROUP_LINK = "https://t.me/RecheBingoBot"
ADMIN_USERNAME = "@RecheBingoBot"

bot = telebot.TeleBot(BOT_TOKEN)
seen_deposits = set()
seen_withdrawals = set()
initialized_watchers = False


def get_user_data(tg_id: int, full_name: str = "ተጫዋች") -> dict:
    try:
        r = requests.get(f"{DB_URL}/users/{tg_id}.json", timeout=8)
        data = r.json()
        if isinstance(data, dict):
            bal = int(round(data.get("balance", 0))) if isinstance(data.get("balance"), (int, float)) else 0
            name = data.get("name") or full_name
            return {"name": name, "balance": max(0, bal)}
        requests.patch(
            f"{DB_URL}/users/{tg_id}.json",
            json={"name": full_name, "balance": 0},
            timeout=8,
        )
    except Exception as e:
        print("DB read error:", e)
    return {"name": full_name, "balance": 0}


def set_user_balance(tg_id: int, new_balance: int) -> int:
    clean_bal = max(0, int(round(new_balance)))
    try:
        requests.patch(
            f"{DB_URL}/users/{tg_id}.json",
            json={"balance": clean_bal},
            timeout=8,
        )
    except Exception as e:
        print("DB write error:", e)
    return clean_bal


def watch_transactions_loop():
    global initialized_watchers
    while True:
        try:
            dep_data = requests.get(f"{DB_URL}/deposits.json", timeout=8).json()
            if isinstance(dep_data, dict):
                for uid, items in dep_data.items():
                    if isinstance(items, dict):
                        for push_key, item in items.items():
                            unique_key = f"{uid}:{push_key}"
                            if unique_key not in seen_deposits:
                                seen_deposits.add(unique_key)
                                if initialized_watchers and isinstance(item, dict) and item.get("status") == "pending":
                                    pname = item.get("name", "ተጫዋች")
                                    tx = item.get("tx", "")
                                    msg = (
                                        "💳 *አዲስ የገቢ (Deposit) ጥያቄ!*\n\n"
                                        f"👤 *ተጫዋች:* {pname}\n"
                                        f"🆔 *User ID:* `{uid}`\n"
                                        f"🧾 *TX / SMS:* `{tx}`\n\n"
                                        f"ለማጽደቅ፦ `/add {uid} መጠን`"
                                    )
                                    try:
                                        bot.send_message(ADMIN_ID, msg, parse_mode="Markdown")
                                    except Exception as e:
                                        print("Deposit alert error:", e)

            wd_data = requests.get(f"{DB_URL}/withdrawals.json", timeout=8).json()
            if isinstance(wd_data, dict):
                for uid, items in wd_data.items():
                    if isinstance(items, dict):
                        for push_key, item in items.items():
                            unique_key = f"{uid}:{push_key}"
                            if unique_key not in seen_withdrawals:
                                seen_withdrawals.add(unique_key)
                                if initialized_watchers and isinstance(item, dict) and item.get("status") == "pending":
                                    pname = item.get("name", "ተጫዋች")
                                    acc = item.get("account", "")
                                    amt = item.get("amount", 0)
                                    rem = item.get("remainingBalance", 0)
                                    msg = (
                                        "💸 *አዲስ የወጪ (Withdraw) ጥያቄ!*\n\n"
                                        f"👤 *ተጫዋች:* {pname}\n"
                                        f"🆔 *User ID:* `{uid}`\n"
                                        f"💵 *መጠን:* `{amt} ብር`\n"
                                        f"🏦 *አካውንት/ስልክ:* `{acc}`\n"
                                        f"💰 *ቀሪ Balance:* `{rem} ብር`\n\n"
                                        f"ተከፍሏል ለማለት፦ `/approve_wd {uid} {amt}`"
                                    )
                                    try:
                                        bot.send_message(ADMIN_ID, msg, parse_mode="Markdown")
                                    except Exception as e:
                                        print("Withdraw alert error:", e)

            initialized_watchers = True
        except Exception as e:
            print("Watcher loop error:", e)

        time.sleep(5)


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn_play = KeyboardButton("🎲 Play Reche Bingo", web_app=WebAppInfo(url=WEBAPP_URL))
    btn_deposit = KeyboardButton("💳 Deposit 💰")
    btn_withdraw = KeyboardButton("💸 Withdraw 💰")
    btn_balance = KeyboardButton("💰 Balance")
    btn_rules = KeyboardButton("📜 How to Play")
    btn_group = KeyboardButton("👥 Join Group")
    btn_contact = KeyboardButton("📞 Contact Us")

    kb.add(btn_play)
    kb.add(btn_deposit, btn_withdraw)
    kb.add(btn_balance, btn_rules)
    kb.add(btn_group, btn_contact)
    return kb


@bot.message_handler(commands=["start"])
def handle_start(message):
    u = message.from_user
    full_name = " ".join([x for x in [u.first_name, u.last_name] if x]) or (u.username or "ተጫዋች")
    user_info = get_user_data(u.id, full_name)
    bal = user_info["balance"]

    text = (
        f"🎲 *Welcome to Reche Bingo, {full_name}!*\n"
        f"💰 *Balance:* `{bal} ብር`\n\n"
        "24/7 ክፍት የሆነ የReche Bingo ጨዋታ!\n"
        "ካርቴላ ይምረጡ፣ የሚጠሩትን ቁጥሮች ይከታተሉ እና *BINGO* በማለት ያሸንፉ!\n"
        "ለመጫወት ከታች ያለውን *🎲 Play Reche Bingo* ይጫኑ።"
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=main_menu_keyboard())


@bot.message_handler(func=lambda m: m.text == "💰 Balance")
def handle_balance(message):
    u = message.from_user
    full_name = " ".join([x for x in [u.first_name, u.last_name] if x]) or (u.username or "ተጫዋች")
    user_info = get_user_data(u.id, full_name)
    bot.send_message(
        message.chat.id,
        f"💰 *የእርስዎ ቀሪ ሂሳብ (Balance):* `{user_info['balance']} ብር`\n"
        f"🆔 *ID:* `{u.id}`",
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(),
    )


@bot.message_handler(func=lambda m: m.text == "💳 Deposit 💰")
def handle_deposit(message):
    text = (
        "💳 *ገቢ ማድረጊያ (Deposit)*\n\n"
        f"📱 *Telebirr:* `{TELEBIRR_PHONE}` ({TELEBIRR_NAME})\n"
        f"🏦 *CBE Birr:* `{CBE_ACCOUNT}` ({CBE_NAME})\n\n"
        "1️⃣ ከላይ ባለው አካውንት ብር ይላኩ\n"
        "2️⃣ *🎲 Play Reche Bingo* ገብተው *+ ገቢ (Deposit)* በመንካት የደረሰኝ ኮድ/SMS ያስገቡ\n"
        "3️⃣ አድሚኑ ሲያጸድቅ ሂሳብዎ ወዲያውኑ ይጨምራል"
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=main_menu_keyboard())


@bot.message_handler(func=lambda m: m.text == "💸 Withdraw 💰")
def handle_withdraw(message):
    text = (
        "💸 *ወጪ ማውጫ (Withdraw)*\n\n"
        "ወጪ ለማውጣት *🎲 Play Reche Bingo* ከፍተው *- ወጪ (Withdraw)* ይጫኑ፣ "
        "የመቀበያ ስልክ/CBE አካውንት እና የብር መጠን አስገብተው ያስገቡ።"
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=main_menu_keyboard())


@bot.message_handler(func=lambda m: m.text == "📜 How to Play")
def handle_how_to_play(message):
    text = (
        "📜 *የReche Bingo ጨዋታ ህግጋት*\n\n"
        "• 1 ካርቴላ = 10 ብር\n"
        "• በአንድ ዙር እስከ 3 ካርቴላ መምረጥ ይችላሉ\n"
        "• የተጠሩትን ቁጥሮች በ5×5 ሰሌዳዎ ላይ ምልክት ያድርጉ\n"
        "• አግድም፣ ቋሚ ወይም ሰያፍ መስመር ሲያሟሉ *🏆 BINGO!* ይጫኑ"
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=main_menu_keyboard())


@bot.message_handler(func=lambda m: m.text == "👥 Join Group")
def handle_group(message):
    bot.send_message(
        message.chat.id,
        f"👥 *የReche Bingo ግሩፕ:*\n{GROUP_LINK}",
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(),
    )


@bot.message_handler(func=lambda m: m.text == "📞 Contact Us")
def handle_contact(message):
    bot.send_message(
        message.chat.id,
        f"📞 *ድጋፍ እና አድሚን:*\n{ADMIN_USERNAME}\n"
        f"Telebirr: `{TELEBIRR_PHONE}` | CBE: `{CBE_ACCOUNT}`\n\n"
        "እርዳታ ከፈለጉ የጥያቄ መልዕክትዎን እዚሁ ይጻፉ — በቀጥታ ለአድሚኑ ይደርሳል።",
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(),
    )


@bot.message_handler(commands=["add"])
def admin_add_balance(message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) != 3:
        bot.reply_to(message, "አጠቃቀም፦ `/add <user_id> <amount>`", parse_mode="Markdown")
        return
    try:
        uid = int(parts[1])
        amount = int(round(float(parts[2])))
    except ValueError:
        bot.reply_to(message, "እባክዎ ትክክለኛ ID እና የብር መጠን ያስገቡ።")
        return

    current = get_user_data(uid)["balance"]
    new_bal = set_user_balance(uid, current + amount)
    bot.reply_to(message, f"✅ ለ `{uid}` *+{amount} ብር* ተጨምሯል። አዲስ Balance፦ `{new_bal} ብር`", parse_mode="Markdown")
    try:
        bot.send_message(uid, f"🎉 ገቢዎ ተረጋግጧል! *+{amount} ብር* ገብቷል። አዲስ Balance፦ `{new_bal} ብር`", parse_mode="Markdown")
    except Exception:
        pass


@bot.message_handler(commands=["set"])
def admin_set_balance(message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) != 3:
        bot.reply_to(message, "አጠቃቀም፦ `/set <user_id> <amount>`", parse_mode="Markdown")
        return
    try:
        uid = int(parts[1])
        amount = int(round(float(parts[2])))
    except ValueError:
        bot.reply_to(message, "እባክዎ ትክክለኛ ID እና የብር መጠን ያስገቡ።")
        return

    new_bal = set_user_balance(uid, amount)
    bot.reply_to(message, f"✅ የ `{uid}` Balance ወደ `{new_bal} ብር` ተስተካክሏል።", parse_mode="Markdown")


@bot.message_handler(commands=["approve_wd"])
def admin_approve_withdraw(message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) != 3:
        bot.reply_to(message, "አጠቃቀም፦ `/approve_wd <user_id> <amount>`", parse_mode="Markdown")
        return
    try:
        uid = int(parts[1])
        amount = int(round(float(parts[2])))
    except ValueError:
        bot.reply_to(message, "እባክዎ ትክክለኛ ID እና የብር መጠን ያስገቡ።")
        return

    current = get_user_data(uid)["balance"]
    if amount > current:
        bot.reply_to(message, f"❌ የተጫዋቹ Balance `{current} ብር` ብቻ ነው፤ `{amount} ብር` ማውጣት አይቻልም።", parse_mode="Markdown")
        return

    new_bal = set_user_balance(uid, current - amount)
    bot.reply_to(message, f"💸 የ `{uid}` የ `{amount} ብር` ወጪ ተጸድቋል። ቀሪ Balance፦ `{new_bal} ብር`", parse_mode="Markdown")
    try:
        bot.send_message(uid, f"✅ የ `{amount} ብር` ወጪ ጥያቄዎ ተፈጽሟል። ቀሪ Balance፦ `{new_bal} ብር`", parse_mode="Markdown")
    except Exception:
        pass


@bot.message_handler(commands=["pending"])
def admin_pending(message):
    if message.from_user.id != ADMIN_ID:
        return
    lines = ["📋 *የመጠባበቂያ (Pending) ጥያቄዎች*\n"]
    try:
        dep_res = requests.get(f"{DB_URL}/deposits.json", timeout=8).json()
        if isinstance(dep_res, dict):
            lines.append("*💳 ገቢ (Deposits):*")
            for uid, items in dep_res.items():
                if isinstance(items, dict):
                    for k, v in items.items():
                        if isinstance(v, dict) and v.get("status") == "pending":
                            lines.append(f"• ID `{uid}` ({v.get('name', '')}): `{v.get('tx', '')}`")

        wd_res = requests.get(f"{DB_URL}/withdrawals.json", timeout=8).json()
        if isinstance(wd_res, dict):
            lines.append("\n*💸 ወጪ (Withdrawals):*")
            for uid, items in wd_res.items():
                if isinstance(items, dict):
                    for k, v in items.items():
                        if isinstance(v, dict) and v.get("status") == "pending":
                            lines.append(f"• ID `{uid}` ({v.get('name', '')}): `{v.get('account', '')}` ({v.get('amount', 0)} ብር)")
    except Exception as e:
        lines.append(f"Error: {e}")

    if len(lines) == 1:
        lines.append("ምንም የመጠባበቂያ ጥያቄ የለም።")
    bot.reply_to(message, "\n".join(lines), parse_mode="Markdown")


@bot.message_handler(commands=["reply"])
def admin_reply_user(message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split(maxsplit=2)
    if len(parts) < 3:
        bot.reply_to(message, "አጠቃቀም፦ `/reply <user_id> <መልዕክት>`", parse_mode="Markdown")
        return
    try:
        uid = int(parts[1])
        reply_text = parts[2].strip()
    except ValueError:
        bot.reply_to(message, "እባክዎ ትክክለኛ user_id ያስገቡ።")
        return
    try:
        bot.send_message(uid, f"📩 *ከአድሚን የተላከ መልዕክት:*\n{reply_text}", parse_mode="Markdown")
        bot.reply_to(message, f"✅ መልዕክቱ ወደ `{uid}` ተልኳል።", parse_mode="Markdown")
    except Exception as e:
        bot.reply_to(message, f"❌ መላክ አልተቻለም፦ `{e}`", parse_mode="Markdown")


@bot.message_handler(func=lambda m: True, content_types=["text"])
def forward_support_to_admin(message):
    u = message.from_user
    if u.id == ADMIN_ID:
        return
    full_name = " ".join([x for x in [u.first_name, u.last_name] if x]) or (u.username or "ተጫዋች")
    username_str = f"@{u.username}" if u.username else "የለም"
    admin_msg = (
        "🆘 *የተጫዋች የእርዳታ / መልዕክት ጥያቄ*\n\n"
        f"👤 *ስም:* {full_name}\n"
        f"🔗 *Username:* {username_str}\n"
        f"🆔 *ID:* `{u.id}`\n"
        f"💬 *መልዕክት:* {message.text}\n\n"
        f"መልስ ለመስጠት፦ `/reply {u.id} መልዕክትዎ` ይላኩ።"
    )
    try:
        bot.send_message(ADMIN_ID, admin_msg, parse_mode="Markdown")
        bot.reply_to(message, "✅ የእርዳታ መልዕክትዎ ለአድሚኑ ተልኳል። በቅርቡ ምላሽ ያገኛሉ።")
    except Exception as e:
        print("Failed to forward to admin:", e)


if __name__ == "__main__":
    bot.remove_webhook()
    threading.Thread(target=watch_transactions_loop, daemon=True).start()
    print("Reche Bingo bot with Live Deposit/Withdraw Alerts started...")
    while True:
        try:
            bot.infinity_polling(skip_pending=True, timeout=20, long_polling_timeout=20)
        except Exception as e:
            print("Polling error, retrying in 3s:", e)
            time.sleep(3)

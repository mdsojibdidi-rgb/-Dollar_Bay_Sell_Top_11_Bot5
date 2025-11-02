import json, os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes

BOT_TOKEN = "7972546972:AAGrOh-Qei6oFW3JIsjtDTZF_T25ZA5EIbk"  # এখানে আপনার BotFather থেকে পাওয়া টোকেন বসাবেন

DATA_FILE = "data.json"

def load_data():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def ensure_user(data, user_id):
    if str(user_id) not in data:
        data[str(user_id)] = {"balance": 0, "refer": 0}
        return True
    return False

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    data = load_data()
    ensure_user(data, user.id)
    save_data(data)

    text = "🦌 টাকার হরিণে স্বাগতম!\n\nনিচের মেনু থেকে বেছে নিন:"
    keyboard = [
        [InlineKeyboardButton("💰 ব্যালেন্স", callback_data="balance"),
         InlineKeyboardButton("👥 রেফার", callback_data="refer")],
        [InlineKeyboardButton("🎥 বিজ্ঞাপন দেখুন", callback_data="ads")],
        [InlineKeyboardButton("💵 উত্তোলন", callback_data="withdraw"),
         InlineKeyboardButton("🎧 সাপোর্ট", callback_data="support")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(text, reply_markup=reply_markup)

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = query.from_user
    data = load_data()
    ensure_user(data, user.id)
    await query.answer()

    if query.data == "balance":
        bal = data[str(user.id)]["balance"]
        await query.edit_message_text(f"💳 আপনার ব্যালেন্স: ৳{bal}")
    elif query.data == "refer":
        bot_username = context.bot.username
        link = f"https://t.me/{bot_username}?start={user.id}"
        await query.edit_message_text(f"👥 আপনার রেফার লিংক:\n{link}")
    elif query.data == "ads":
        await query.edit_message_text("🎬 বিজ্ঞাপন দেখুন:\nhttps://t.me/takarhorin_ads")
    elif query.data == "withdraw":
        await query.edit_message_text("💵 ন্যূনতম উত্তোলন: ৳100\n\nযোগাযোগ করুন: @Sojib_Tech_Support")
    elif query.data == "support":
        await query.edit_message_text("🎧 সাপোর্টে যোগাযোগ করুন: @Sojib_Tech_Support")

def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button))
    print("🤖 টাকার হরিণ বট চালু হয়েছে...")
    app.run_polling()

if __name__ == "__main__":
    main()
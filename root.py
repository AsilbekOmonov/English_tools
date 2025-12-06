from telegram.ext import (ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes,
                          filters)
from telegram import Update,ReplyKeyboardMarkup
import os
from dotenv import load_dotenv
import sqlite3
from pathlib import Path


load_dotenv()
Token = os.getenv("tg_token")

async def on_startup(app):
    print("✅ Бот запущен")
    await app.bot.set_my_commands([
        ("start", "Запустить бота")
    ])


app = (
    ApplicationBuilder()
    .token(Token)
    .post_init(on_startup)
    .build()
)


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    import traceback
    from datetime import datetime
    error_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n‼️[{error_time}] Ошибка в Telegram боте:")
    print("-" * 80)
    print(f"Тип ошибки: {type(context.error).__name__}")
    print(f"Описание: {context.error}")
    print("Стек вызовов:")
    traceback.print_exc()
    print("-" * 80)
    msg = "⚠️ Произошла ошибка. Попробуйте снова."
    if update and update.callback_query:
        await update.callback_query.message.reply_text(msg)
    elif update and update.message:
        await update.message.reply_text(msg)
app.add_error_handler(error_handler)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    keyboard = [["listening"],["reading"]]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text("----🔃----", reply_markup=reply_markup)






async def listening(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [["🔙"], ["📊data"], ["⚙️tools for data"]]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text("----🔃----", reply_markup=reply_markup)
    context.user_data["bot"] = "listening"

async def reading(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [["🔙"], ["📊data"], ["⚙️tools for data"]]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text("----🔃----", reply_markup=reply_markup)
    context.user_data["bot"] = "reading"


async def show_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [["🔙"],["users list"]]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text("----🔃----", reply_markup=reply_markup)
    if context.user_data["bot"] == "listening":
        db_dir = Path(__file__).parent / "listening"
    elif context.user_data["bot"] == "reading":
        db_dir = Path(__file__).parent / "reading"
    else:
        await update.message.reply_text("oshibka pri opredeleniye bota")
        return
    db_dir.mkdir(exist_ok=True)
    db_path = db_dir / "database.sqlite"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users")
    user_count = cursor.fetchone()[0] or 0
    cursor.execute("SELECT SUM(token_sum) FROM users")
    total_tokens = cursor.fetchone()[0] or 0
    conn.close()
    await update.message.reply_text(
        f"📊 Статистика:\n"
        f"👥 Пользователей: {user_count}\n"
        f"💰 Общая сумма токенов: {total_tokens}"
    )


async def users_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [["🔙"]]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text("----🔃----", reply_markup=reply_markup)
    bot_type = context.user_data.get("bot")
    if bot_type == "listening":
        db_dir = Path(__file__).parent / "listening"
    elif bot_type == "reading":
        db_dir = Path(__file__).parent / "reading"
    else:
        await update.message.reply_text("oshibka pri opredeleniye bota")
        return
    db_dir.mkdir(exist_ok=True)
    db_path = db_dir / "database.sqlite"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT nickname, token_sum 
        FROM users 
        ORDER BY token_sum DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    for nickname, token_sum in rows:
        await update.message.reply_text(f"{nickname} — {token_sum}")



async def data_tools(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [["🔍user items"],["➕create database"],["🔙"]]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text("----🔃----", reply_markup=reply_markup)


async def create_db(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [["🔙"], ["📊data"], ["⚙️tools for data"]]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text("----🔃----", reply_markup=reply_markup)
    if context.user_data["bot"] == "listening":
        db_dir = Path(__file__).parent / "listening"
    elif context.user_data["bot"] == "reading":
        db_dir = Path(__file__).parent / "reading"
    else:
        await update.message.reply_text("oshibka pri opredeleniye bota")
        return
    db_dir.mkdir(exist_ok=True)
    db_path = db_dir / "database.sqlite"


    if db_path.exists():
        await update.message.reply_text("База данных уже существует ❌")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nickname TEXT NOT NULL,
        tg_id INTEGER NOT NULL UNIQUE,
        token_sum REAL DEFAULT 0
    )
    """)
    conn.commit()
    conn.close()
    await update.message.reply_text("База данных и таблица users созданы ✅")

async def user_items(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [["nickname"], ["tg ID"], ["telephone number"], ["🔙"]]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text("найти по ..", reply_markup=reply_markup)

async def by_nk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [["🔙"]]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text("введите nickname пользователя", reply_markup=reply_markup)
    context.user_data["state"] = "nick_name"


async def by_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [["🔙"]]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text("введите telegram ID пользователя", reply_markup=reply_markup)
    context.user_data["state"] = "tg_id"


async def by_t_ph(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [["🔙"]]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text("введите номер телефона пользователя", reply_markup=reply_markup)
    context.user_data["state"] = "t_number"




async def text_dispatcher(update: Update, context: ContextTypes.DEFAULT_TYPE):
    value = update.message.text.strip()
    state = context.user_data.get("state")
    if context.user_data["bot"] == "listening":
        db_dir = Path(__file__).parent / "listening"
    elif context.user_data["bot"] == "reading":
        db_dir = Path(__file__).parent / "reading"
    else:
        await update.message.reply_text("oshibka pri opredeleniye bota")
        return
    db_dir.mkdir(exist_ok=True)
    db_path = db_dir / "database.sqlite"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    if state == "nick_name":
        cursor.execute("""
                    SELECT nickname, tg_id, telephone_number, token_sum
                    FROM users
                    WHERE nickname = ?
                """, (value,))
        row = cursor.fetchone()

        if not row:
            await update.message.reply_text("Такого nickname нет в базе.")
        else:
            nickname, tg_id, phone, token_sum = row
            await update.message.reply_text(
                f"Данные:\n"
                f"nickname: {nickname}\n"
                f"tg_id: {tg_id}\n"
                f"phone: {phone}\n"
                f"tokens: {token_sum}"
            )
    elif state == "tg_id":
        cursor.execute("""
                    SELECT nickname, tg_id, telephone_number, token_sum
                    FROM users
                    WHERE tg_id = ?
                """, (value,))
        row = cursor.fetchone()

        if not row:
            await update.message.reply_text("Такого tg_id нет в базе.")
        else:
            nickname, tg_id, phone, token_sum = row
            await update.message.reply_text(
                f"Данные:\n"
                f"nickname: {nickname}\n"
                f"tg_id: {tg_id}\n"
                f"phone: {phone}\n"
                f"tokens: {token_sum}"
            )
    elif state == "t_number":
        cursor.execute("""
                    SELECT nickname, tg_id, telephone_number, token_sum
                    FROM users
                    WHERE telephone_number = ?
                """, (value,))
        row = cursor.fetchone()

        if not row:
            await update.message.reply_text("Такого номера нет в базе.")
        else:
            nickname, tg_id, phone, token_sum = row
            await update.message.reply_text(
                f"Данные:\n"
                f"nickname: {nickname}\n"
                f"tg_id: {tg_id}\n"
                f"phone: {phone}\n"
                f"tokens: {token_sum}"
            )
    else:
        await update.message.reply_text("Не понимаю состояние.")




app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT & filters.Regex("^listening$"), listening, block=False))
app.add_handler(MessageHandler(filters.TEXT & filters.Regex("^reading$"), reading, block=False))
app.add_handler(MessageHandler(filters.TEXT & filters.Regex("^🔙$"), start, block=False))
app.add_handler(MessageHandler(filters.TEXT & filters.Regex("^📊data$"), show_data, block=False))
app.add_handler(MessageHandler(filters.TEXT & filters.Regex("^⚙️tools for data$"), data_tools, block=False))

app.add_handler(MessageHandler(filters.TEXT & filters.Regex("^🔍user items$"), user_items, block=False))
app.add_handler(MessageHandler(filters.TEXT & filters.Regex("^users list$"), users_list, block=False))
app.add_handler(MessageHandler(filters.TEXT & filters.Regex("^nickname$"), by_nk, block=False))
app.add_handler(MessageHandler(filters.TEXT & filters.Regex("^tg ID$"), by_id, block=False))
app.add_handler(MessageHandler(filters.TEXT & filters.Regex("^telephone number$"), by_t_ph, block=False))
app.add_handler(MessageHandler(filters.TEXT & filters.Regex("^➕create database$"), create_db, block=False))

app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_dispatcher, block=False))


if __name__ == "__main__":
    app.run_polling()
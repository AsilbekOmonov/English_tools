from telegram import (Update,
                      InlineKeyboardButton, InlineKeyboardMarkup, )
from telegram.ext import ContextTypes
import re
import json
import asyncio
from openai import AsyncOpenAI
from dotenv import load_dotenv
import os
import tiktoken
from db import check_reg,register,add_token_in_db



async def start(update:Update, context:ContextTypes.DEFAULT_TYPE):
    if not check_reg(update.message.from_user.id):
        register(update.message.from_user.username,update.message.from_user.id)
    await update.message.reply_text("Salom👋🏾\nListening bilan ishlashga yordam beraman")
    await update.message.reply_text("Tashachi listeningni")

async def open_audio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    file_obj = None
    file_name = None
    if message.voice:
        file_obj = message.voice.file_id
        file_name = f"voice_{message.voice.file_unique_id}.ogg"
    elif message.audio:
        file_obj = message.audio.file_id
        file_name = message.audio.file_name or f"audio_{message.audio.file_unique_id}.mp3"
    elif message.document:
        file_obj = message.document.file_id
        file_name = message.document.file_name
    else:
        await update.message.reply_text("togri togri fayl tasha🤬")
        return

    tg_file = await context.bot.get_file(file_obj)
    import aiohttp
    from io import BytesIO

    async with aiohttp.ClientSession() as session:
        async with session.get(tg_file.file_path) as resp:
            data = await resp.read()
    bio = BytesIO(data)
    bio.name = file_name
    await quloq(bio, update, context)



load_dotenv()
GPT_token = os.getenv("gpt_token")
client = AsyncOpenAI(api_key=GPT_token)


async def quloq(file, update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("hozi, bir minut🧐")
    resp = await client.audio.transcriptions.create(
        model="whisper-1",
        file=file
    )
    context.user_data["text"] = resp.text

    encoding = tiktoken.encoding_for_model("gpt-4")
    whisper_tokens = len(encoding.encode(resp.text))
    user_id = update.message.from_user.id
    add_token_in_db(user_id, whisper_tokens)

    await update.message.reply_text(context.user_data["text"])
    keyboard = [
        [InlineKeyboardButton("✅albatta", callback_data="kerak")],
        [InlineKeyboardButton("❌yoq", callback_data="kerakemas")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("sozlariyam keremi?", reply_markup=reply_markup)


def extract_words(text: str):
    words = re.findall(r"[A-Za-zА-Яа-я0-9']+", text)
    seen = set()
    result = []
    for w in words:
        if len(w) > 2 and w not in seen:
            seen.add(w)
            result.append(w)
    return result


async def words_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.delete()
    if query.data == "kerak":
        text = context.user_data["text"]
        words = extract_words(text)
        await query.message.reply_text(f"{len(words)} ta sozni tarjima qilayapman, kutib tur")
        prompt = f"""
        Siz kontekst asosida tarjima qiluvchi asistentsiz.

        Matn:
        {text}

        So'zlar ro'yxati (aniq {len(words)} ta):
        {words}

        Vazifangiz:
        1. Har bir so'zni matn kontekstiga qarab tarjima qiling (uzbek tiliga).
        2. Har bir so'z uchun uzbek tilida aniq, qisqa va kontekstga mos izoh (definition) bering.
        3. Natija faqat JSON formatida qaytarilsin.
        4. JSON ichida "words" massivida elementlar soni aynan {len(words)} ta bo'lishi shart.
        5. Hech qanday qo'shimcha matn, tushuntirish yoki izoh bo'lmasin — faqat JSON.

        JSON formati:
        {{
          "words": [
            {{
              "word": "so'z",
              "translation": "kontekstga mos tarjima (uzbek)",
              "definition": "kontekst asosidagi izoh (uzbek)"
            }},
            ...
          ]
        }}
        """
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful assistant that responds in JSON format only."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.0,
            response_format={"type": "json_object"}
        )
        gpt_output = response.choices[0].message.content

        gpt_tokens = response.usage.total_tokens
        user_id = query.from_user.id
        add_token_in_db(user_id, gpt_tokens)

        word_data = json.loads(gpt_output)
        word_list = word_data["words"]
        for word_dict in word_list:
            await query.message.reply_text(
                f"<b>{word_dict['word']}</b> → <i>{word_dict['translation']}</i>\n"
                "────────────────────\n"
                f"<i>definition: {word_dict['definition']}</i>",
                parse_mode="HTML"
            )
            await asyncio.sleep(0.5)
        await query.message.reply_text("boldi✅")

    elif query.data == "kerakemas":
        context.user_data.clear()
from telegram import (Update,
                      InlineKeyboardButton, InlineKeyboardMarkup, )
from telegram.ext import ContextTypes
import base64
import io
import os
from openai import AsyncOpenAI
from dotenv import load_dotenv
import pytesseract
from PIL import Image
import re
import json
import asyncio
from db import check_reg,register,add_token_in_db




async def start(update:Update, context:ContextTypes.DEFAULT_TYPE):
    if not check_reg(update.message.from_user.id):
        register(update.message.from_user.username,update.message.from_user.id)
    await update.message.reply_text("Salom👋🏾\nReading bilan ishlashni ossonlashtiraman")
    await update.message.reply_text("Readingni rasmini tashlachi")



load_dotenv()
GPT_token = os.getenv("gpt_token")
client = AsyncOpenAI(api_key=GPT_token)

async def upload_foto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    photo = update.message.photo[-1]
    file = await photo.get_file()
    photo_bytes = await file.download_as_bytearray()
    await update.message.reply_text("Rasimni analiz qilayapman🧐")
    img = Image.open(io.BytesIO(photo_bytes))
    data_uri = f"data:image/jpeg;base64,{base64.b64encode(photo_bytes).decode()}"
    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Извлеки весь текст с изображения. Верни ТОЛЬКО текст."},
                        {"type": "image_url", "image_url": {"url": data_uri}}
                    ]
                }
            ]
        )
        ocr_text = response.choices[0].message.content.strip()
        tokens_used = response.usage.total_tokens
        user_id = update.message.from_user.id
        if check_reg(user_id):
            add_token_in_db(user_id, tokens_used)
        if not ocr_text or "Sorry" in ocr_text:
            raise ValueError("Vision returned invalid text")
    except Exception as e:
        print(f"[OCR fallback] OpenAI Vision failed: {e}")
        try:
            ocr_text = pytesseract.image_to_string(img, lang="rus")
        except Exception as e2:
            await update.message.reply_text(f"Ошибка OCR: {e2}")
            return
    if not ocr_text.strip():
        await update.message.reply_text("rasimni tushunmadim🥴")
        return
    await words_gen(ocr_text, update, context)

def extract_words(text: str):
    words = re.findall(r"[A-Za-zА-Яа-я0-9']+", text)
    seen = set()
    result = []
    for w in words:
        if len(w) > 2 and w not in seen:
            seen.add(w)
            result.append(w)
    return result

async def words_gen(text, update: Update, context: ContextTypes.DEFAULT_TYPE):
    words = extract_words(text)
    await update.message.reply_text(f"{len(words)} ta sozni tarjima qilayapman, kutib tur")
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
    user_id = update.message.from_user.id
    add_token_in_db(user_id, gpt_tokens)

    word_data = json.loads(gpt_output)
    word_list = word_data["words"]
    for word_dict in word_list:
        await update.message.reply_text(
            f"<b>{word_dict['word']}</b> → <i>{word_dict['translation']}</i>\n"
            "────────────────────\n"
            f"<i>definition: {word_dict['definition']}</i>",
            parse_mode="HTML"
        )
        await asyncio.sleep(0.5)
    await update.message.reply_text("boldi✅")
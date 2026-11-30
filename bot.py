
import os
import re
import sqlite3
import logging
import unicodedata

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters
)

# AYARLAR
TOKEN = os.environ["9256647797:AAH7Ma0FxlVtfpfxzuVUgIUF0EeQIS2xfO0"]
CHANNEL = "NoirProductionx"

PLAYER, MATCH = range(2)

logging.basicConfig(level=logging.INFO)

# VERİTABANI
db = sqlite3.connect("clips.db", check_same_thread=False)

db.execute("""
CREATE TABLE IF NOT EXISTS clips (
    message_id INTEGER PRIMARY KEY,
    caption TEXT,
    link TEXT
)
""")

db.commit()


def normalize(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    text = "".join(
        c for c in text
        if not unicodedata.combining(c)
    )
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return " ".join(text.split())


# BAŞLANGIÇ
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
        "⚽ Hoş geldin!\n\n"
        "Aradığın futbol compunu yaz."
    )

    return PLAYER


# FUTBOLCU İSMİ
async def player_name(update: Update, context: ContextTypes.DEFAULT_TYPE):

    context.user_data["player"] = update.message.text.strip()

    await update.message.reply_text(
        "Güzel. Hangi Maçın Compunu Arıyorsun"
    )

    return MATCH


# MAÇ İSMİ VE ARAMA
async def match_name(update: Update, context: ContextTypes.DEFAULT_TYPE):

    player = normalize(context.user_data["player"])
    match = normalize(update.message.text)

    await update.message.reply_text("Arama yapılıyor...")

    rows = db.execute(
        "SELECT caption, link FROM clips"
    ).fetchall()

    results = []

    for caption, link in rows:

        caption_normal = normalize(caption or "")

        player_words = player.split()
        match_words = match.split()

        player_found = all(
            word in caption_normal.split()
            for word in player_words
        )

        match_found = all(
            word in caption_normal.split()
            for word in match_words
        )

        if player_found and match_found:
            results.append(link)

    if results:

        await update.message.reply_text(
            f"Bulundu! {len(results)} klip eşleşti."
        )

        for link in results:
            await update.message.reply_text(link)

    else:

        await update.message.reply_text(
            "Üzgünüm, Maalesef Yok\n"
            "İletişim İçin @noireaglesohbet Yazabilirsiniz"
        )

    return ConversationHandler.END


# YENİ KANAL GÖNDERİLERİNİ KAYDET
async def save_channel_post(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    message = update.channel_post

    if not message:
        return

    if message.chat.username != CHANNEL:
        return

    caption = message.caption or message.text or ""

    if not caption.strip():
        return

    link = (
        f"https://t.me/{CHANNEL}/{message.message_id}"
    )

    db.execute(
        """
        INSERT OR REPLACE INTO clips
        (message_id, caption, link)
        VALUES (?, ?, ?)
        """,
        (message.message_id, caption, link)
    )

    db.commit()

    logging.info("Yeni klip kaydedildi: %s", caption)


# İPTAL
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
        "Arama iptal edildi. Yeniden başlamak için /start yaz."
    )

    return ConversationHandler.END


# BOTU ÇALIŞTIR
def main():

    app = Application.builder().token(TOKEN).build()

    conversation = ConversationHandler(

        entry_points=[
            CommandHandler("start", start)
        ],

        states={

            PLAYER: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    player_name
                )
            ],

            MATCH: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    match_name
                )
            ]
        },

        fallbacks=[
            CommandHandler("cancel", cancel)
        ]
    )

    app.add_handler(conversation)

    app.add_handler(
        MessageHandler(
            filters.ChatType.CHANNEL,
            save_channel_post
        )
    )

    app.run_polling(
        allowed_updates=Update.ALL_TYPES
    )


if __name__ == "__main__":
    main()

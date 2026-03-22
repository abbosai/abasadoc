#!/usr/bin/env python3
"""
TDSU Hujjat Telegram Bot
Ishga tushirish:
    export TELEGRAM_BOT_TOKEN="your_token_here"
    python bot.py
"""

import os
import logging
import tempfile
from typing import Dict, Any

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

from doc_generator import generate_documents

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ─── Holatlar ────────────────────────────────────────────────────────────────
(
    NAME,         # Ism-familiya
    GROUP,        # Guruh
    FACULTY,      # Fakultet
    DOC_TYPE,     # Hujjat turi
    TOPIC,        # Mavzu
    SECTION_MENU, # Asosiy menyu
    ADD_HEADING,  # Sarlavha
    ADD_TEXT,     # Matn
    ADD_LINKS,    # Adabiyotlar
) = range(9)

# ─── Session ─────────────────────────────────────────────────────────────────
def get_session(context: ContextTypes.DEFAULT_TYPE) -> Dict[str, Any]:
    if "data" not in context.user_data:
        context.user_data["data"] = {
            "name": "", "group": "", "faculty": "", "doc_type": "", "topic": "", "sections": [],
        }
    return context.user_data["data"]


# ─── Klaviaturalar ───────────────────────────────────────────────────────────
def main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("➕ Bo'lim sarlavhasi", callback_data="add_heading")],
        [InlineKeyboardButton("📝 Matn qo'shish",     callback_data="add_text")],
        [InlineKeyboardButton("🔗 Adabiyotlar",        callback_data="add_links")],
        [InlineKeyboardButton("👁 Hozirgi tarkib",    callback_data="preview")],
        [InlineKeyboardButton("✅ Hujjatni yaratish", callback_data="finish")],
    ])


def build_preview(session: dict) -> str:
    if not session["sections"]:
        return "📭 Hali hech narsa qo'shilmagan."
    lines = []
    for item in session["sections"]:
        if item["type"] == "heading":
            lines.append(f"📌 <b>{item['content']}</b>")
        elif item["type"] == "text":
            p = item["content"][:60].replace("\n", " ")
            lines.append(f"   📄 {p}{'…' if len(item['content'])>60 else ''}")
        elif item["type"] == "links":
            lines.append("   🔗 <i>Adabiyotlar ro'yxati</i>")
    return "\n".join(lines)


# ─── /start ──────────────────────────────────────────────────────────────────
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    get_session(context)
    await update.message.reply_text(
        "👋 <b>Assalomu alaykum!</b>\n\n"
        "Bu bot TDSHU talabalari uchun akademik hujjatlarni\n"
        "📄 <b>DOCX</b> va 📋 <b>PDF</b> formatida tayyorlaydi.\n\n"
        "─────────────────────\n"
        "👤 <b>Ism-familiyangizni kiriting:</b>\n"
        "<i>Masalan: Abbos Isagaliyev</i>",
        parse_mode="HTML",
    )
    return NAME


async def cmd_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text("❌ Bekor qilindi. Qayta boshlash: /start")
    return ConversationHandler.END


# ─── Ma'lumot to'plash ────────────────────────────────────────────────────────
async def get_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    name = update.message.text.strip()
    if len(name) < 3:
        await update.message.reply_text("⚠️ Ism kamida 3 ta harf bo'lishi kerak.")
        return NAME
    get_session(context)["name"] = name
    await update.message.reply_text(
        f"✅ <b>Ism:</b> {name}\n\n"
        "🎓 *Guruh raqamingizni kiriting:*\n_Masalan: 7-guruh_",
        parse_mode="HTML",
    )
    return GROUP


async def get_group(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    group = update.message.text.strip()
    get_session(context)["group"] = group
    await update.message.reply_text(
        f"✅ <b>Guruh:</b> {group}\n\n"
        "🏫 <b>Fakultetni kiriting:</b>\n"
        "<i>Masalan: Filologiya va tillarni o'qitish fakulteti</i>",
        parse_mode="HTML",
    )
    return FACULTY


async def get_faculty(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    faculty = update.message.text.strip()
    get_session(context)["faculty"] = faculty
    await update.message.reply_text(
        f"✅ *Fakultet:* {faculty}\n\n"
        "📋 <b>Hujjat turini kiriting:</b>\n"
        "<i>Masalan: Mustaqil ish, Referat, Kurs ishi, Hisobot...</i>",
        parse_mode="HTML",
    )
    return DOC_TYPE



async def get_doc_type(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    doc_type = update.message.text.strip()
    get_session(context)["doc_type"] = doc_type
    await update.message.reply_text(
        f"✅ *Hujjat turi:* {doc_type}\n\n"
        "📖 <b>Mavzuni kiriting:</b>\n"
        "<i>Masalan: Tohir Vattar hikoyasining tarjimasi</i>",
        parse_mode="HTML",
    )
    return TOPIC


async def get_topic(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    topic = update.message.text.strip()
    session = get_session(context)
    session["topic"] = topic
    await update.message.reply_text(
        f"✅ *Ma'lumotlar qabul qilindi!*\n\n"
        f"👤 Ism: {session['name']}\n"
        f"🎓 Guruh: {session['group']}\n"
        f"📋 Tur: {session['doc_type']}\n"
        f"📌 Mavzu: _{topic}_\n\n"
        "─────────────────────\n"
        "Endi hujjat mazmunini kiriting 👇",
        parse_mode="HTML",
        reply_markup=main_keyboard(),
    )
    return SECTION_MENU


# ─── Asosiy menyu ─────────────────────────────────────────────────────────────
async def section_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "add_heading":
        await query.message.reply_text(
            "📌 <b>Sarlavha kiriting:</b>\n<i>Masalan: Kirish, Asosiy qism, Xulosa</i>",
            parse_mode="HTML",
        )
        return ADD_HEADING

    elif data == "add_text":
        await query.message.reply_text(
            "📝 <b>Matn kiriting:</b>\n<i>Bo'sh qator (2x Enter) = yangi abzats</i>",
            parse_mode="HTML",
        )
        return ADD_TEXT

    elif data == "add_links":
        await query.message.reply_text(
            "🔗 *Adabiyotlar va manbalar:*\n\n"
            "Har bir manba yangi qatordan:\n"
            "```\n1. Muallif, Kitob, Yil\n2. Veb-sayt, URL\n```",
            parse_mode="HTML",
        )
        return ADD_LINKS

    elif data == "preview":
        session = get_session(context)
        await query.message.reply_text(
            f"👁 *Hozirgi tarkib:*\n\n"
            f"📋 {session['doc_type']}\n"
            f"📌 _{session['topic']}_\n\n"
            f"{build_preview(session)}",
            parse_mode="HTML",
            reply_markup=main_keyboard(),
        )
        return SECTION_MENU

    elif data == "finish":
        return await do_generate(update, context)

    return SECTION_MENU


# ─── Kontent qo'shish ─────────────────────────────────────────────────────────
async def receive_heading(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text.strip()
    get_session(context)["sections"].append({"type": "heading", "content": text})
    await update.message.reply_text(
        f"✅ Sarlavha qo'shildi: <b>{text}</b>\n\nKeyin nima?",
        parse_mode="HTML", reply_markup=main_keyboard(),
    )
    return SECTION_MENU


async def receive_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text.strip()
    get_session(context)["sections"].append({"type": "text", "content": text})
    words = len(text.split())
    await update.message.reply_text(
        f"✅ Matn qo'shildi <i>{words} so'z</i>\n\nKeyin nima?",
        parse_mode="HTML", reply_markup=main_keyboard(),
    )
    return SECTION_MENU


async def receive_links(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text.strip()
    get_session(context)["sections"].append({"type": "links", "content": text})
    await update.message.reply_text(
        "✅ Adabiyotlar qo'shildi!\n\nKeyin nima?",
        parse_mode="HTML", reply_markup=main_keyboard(),
    )
    return SECTION_MENU


# ─── Hujjat yaratish ──────────────────────────────────────────────────────────
async def do_generate(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    message = query.message if query else update.message
    session = get_session(context)

    if not session["sections"]:
        await message.reply_text(
            "⚠️ Hujjat bo'sh! Avval sarlavha yoki matn qo'shing.",
            reply_markup=main_keyboard(),
        )
        return SECTION_MENU

    status = await message.reply_text("⏳ <b>Hujjat tayyorlanmoqda...</b>", parse_mode="HTML")

    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            safe = session["name"].replace(" ", "_").replace("/", "_")
            docx_path = os.path.join(tmpdir, f"{safe}.docx")
            pdf_path  = os.path.join(tmpdir, f"{safe}.pdf")

            await status.edit_text("⏳ DOCX yaratilmoqda...")
            generate_documents(session, docx_path, pdf_path)
            await status.edit_text("📤 Yuborilmoqda...")

            with open(docx_path, "rb") as f:
                await message.reply_document(
                    document=f,
                    filename=os.path.basename(docx_path),
                    caption=(
                        f"📄 <b>DOCX</b> — {session['name']}\n"
                        f"📋 {session['doc_type']}\n"
                        f"📌 <i>{session['topic']}</i>"
                    ),
                    parse_mode="HTML",
                )
            with open(pdf_path, "rb") as f:
                await message.reply_document(
                    document=f,
                    filename=os.path.basename(pdf_path),
                    caption="📋 <b>PDF</b> format",
                    parse_mode="HTML",
                )

        await status.delete()
        await message.reply_text(
            "🎉 <b>Tayyor!</b> Yangi hujjat uchun /start bosing.",
            parse_mode="HTML",
        )

    except Exception as exc:
        logger.exception("Xato")
        await status.edit_text(
            f"❌ *Xato:*\n`{exc}`\n\nQayta urinib ko'ring yoki /start bosing.",
            parse_mode="HTML",
        )

    return ConversationHandler.END


async def unknown(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❓ Boshlash uchun /start bosing.")


# ─── Ishga tushirish ──────────────────────────────────────────────────────────
# ⬇️ Shu yerga o'z tokeningizni yozing (BotFather dan olasiz)
BOT_TOKEN = "8685823781:AAGaP6qY5xyX4jrZlu_gkpkqycyHbxv0UZM"


def main():
    app = Application.builder().token(BOT_TOKEN).build()

    conv = ConversationHandler(
        entry_points=[CommandHandler("start", cmd_start)],
        states={
            NAME:         [MessageHandler(filters.TEXT & ~filters.COMMAND, get_name)],
            GROUP:        [MessageHandler(filters.TEXT & ~filters.COMMAND, get_group)],
            FACULTY:      [MessageHandler(filters.TEXT & ~filters.COMMAND, get_faculty)],
            DOC_TYPE:     [MessageHandler(filters.TEXT & ~filters.COMMAND, get_doc_type)],
            TOPIC:        [MessageHandler(filters.TEXT & ~filters.COMMAND, get_topic)],
            SECTION_MENU: [CallbackQueryHandler(section_menu)],
            ADD_HEADING:  [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_heading)],
            ADD_TEXT:     [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_text)],
            ADD_LINKS:    [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_links)],
        },
        fallbacks=[CommandHandler("cancel", cmd_cancel)],
        allow_reentry=True,
    )

    app.add_handler(conv)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, unknown))

    logger.info("Bot ishga tushdi. To'xtatish: Ctrl+C")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()

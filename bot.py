from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)
from groq import Groq
import requests
import urllib.parse
from io import BytesIO

# ================= CONFIG =================
import os
from groq import Groq

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not TELEGRAM_BOT_TOKEN or not GROQ_API_KEY:
    raise ValueError("❌ Environment variables missing")

client = Groq(api_key=GROQ_API_KEY)

# ================= MEMORY =================
user_mode = {}     # architecture | tech | study | general
user_style = {}    # modern | cinematic | minimal | japanese | futuristic

# ================= START =================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 *AI Multi-Expert Bot Ready*\n\n"
        "Commands:\n"
        "/mode architecture | tech | study | general\n"
        "/style modern | cinematic | minimal | japanese | futuristic\n"
        "/image <description>\n\n"
        "You can also send images for analysis 📸",
        parse_mode="Markdown"
    )

# ================= MODE =================
async def set_mode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    mode = " ".join(context.args).lower()
    if mode not in ["architecture", "tech", "study", "general"]:
        await update.message.reply_text(
            "Choose mode:\narchitecture | tech | study | general"
        )
        return
    user_mode[update.effective_user.id] = mode
    await update.message.reply_text(f"✅ Mode set to *{mode}*", parse_mode="Markdown")

# ================= STYLE =================
async def set_style(update: Update, context: ContextTypes.DEFAULT_TYPE):
    style = " ".join(context.args).lower()
    styles = ["modern", "cinematic", "minimal", "japanese", "futuristic"]
    if style not in styles:
        await update.message.reply_text(
            "Choose style:\n" + " | ".join(styles)
        )
        return
    user_style[update.effective_user.id] = style
    await update.message.reply_text(f"🎨 Style set to *{style}*", parse_mode="Markdown")

# ================= SYSTEM PROMPT =================
def get_system_prompt(mode):
    prompts = {
        "architecture": (
            "You are a senior architect. Explain design, materials, lighting, planning "
            "and improvements in simple Hinglish."
        ),
        "tech": (
            "You are a software and automation expert. Explain clearly in simple Hinglish."
        ),
        "study": (
            "You are a patient teacher. Explain concepts step-by-step in simple Hinglish."
        ),
        "general": (
            "You are a helpful AI assistant. Answer clearly and politely in simple Hinglish."
        )
    }
    return prompts.get(mode, prompts["general"])

# ================= PROMPT ENHANCER =================
def enhance_prompt(text, style):
    base = (
        f"{text}, architectural visualization, ultra realistic, "
        "correct scale, material realism, professional lighting, 8K render"
    )

    style_map = {
        "modern": "clean lines, glass and concrete",
        "cinematic": "dramatic lighting, strong shadows",
        "minimal": "simple forms, neutral colors",
        "japanese": "zen, wood and concrete, soft daylight",
        "futuristic": "parametric forms, advanced materials"
    }

    return base + ", " + style_map.get(style, "")

# ================= IMAGE GENERATION =================
async def image_gen(update: Update, context: ContextTypes.DEFAULT_TYPE):
    prompt = " ".join(context.args)
    if not prompt:
        await update.message.reply_text("❌ /image ke baad description likho")
        return

    style = user_style.get(update.effective_user.id, "modern")
    final_prompt = enhance_prompt(prompt, style)

    encoded = urllib.parse.quote(final_prompt)
    image_url = f"https://image.pollinations.ai/prompt/{encoded}?width=1024&height=1024"

    await update.message.reply_text("🖼️ Image generate ho rahi hai...")

    await update.message.reply_photo(
        photo=image_url,
        caption="📐 Architectural Visualization (Free AI)"
    )

# ================= IMAGE ANALYSIS =================
async def image_analysis(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🧠 Image received. Analysing...")

    analysis_prompt = (
        "You are a senior architect.\n"
        "Analyse the given image and explain:\n"
        "- Style\n- Materials\n- Lighting\n- Planning\n- Strengths\n- Improvements\n\n"
        "Explain in simple Hinglish."
    )

    ai = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {"role": "system", "content": "You are a senior architect."},
            {"role": "user", "content": analysis_prompt}
        ]
    )

    await update.message.reply_text(
        "📐 *Image Analysis:*\n\n" + ai.choices[0].message.content,
        parse_mode="Markdown"
    )

# ================= TEXT CHAT =================
async def ai_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    mode = user_mode.get(update.effective_user.id, "general")

    ai = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {"role": "system", "content": get_system_prompt(mode)},
            {"role": "user", "content": update.message.text}
        ]
    )

    await update.message.reply_text(ai.choices[0].message.content)

# ================= MAIN =================
def main():
    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("mode", set_mode))
    app.add_handler(CommandHandler("style", set_style))
    app.add_handler(CommandHandler("image", image_gen))

    app.add_handler(MessageHandler(filters.PHOTO, image_analysis))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, ai_reply))

    print("✅ MULTI-MODE AI BOT RUNNING")
    app.run_polling()

if __name__ == "__main__":
    main()

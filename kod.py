
import json
from telegram import (
    Update,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardButton,
    InlineKeyboardMarkup
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
    ContextTypes
)

# =========================
# SETTINGS
# =========================

TOKEN = "8669881866:AAHooMHm87_dBS4CjILrWkualupBbRZVu0Q"
ADMIN_ID = 7054785724

PUBLIC_CHANNEL = "@kinorix_uz"

PRIVATE_CHANNELS = [
    -1003786535881,
    -1003928806368,
    -1003820734808
]

FILE = "movies.json"

# =========================
# DATABASE
# =========================

def load_movies():
    try:
        with open(FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def save_movies(data):
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(data, f)

movies = load_movies()
user_state = {}
users = set()

# =========================
# MENU
# =========================

def get_menu(user_id):
    buttons = [[KeyboardButton("🎬 Kod kiritish")]]

    if user_id == ADMIN_ID:
        buttons.append([KeyboardButton("➕ Kino qo‘shish")])
        buttons.append([KeyboardButton("📊 Statistika")])

    return ReplyKeyboardMarkup(buttons, resize_keyboard=True)

# =========================
# SUB MENU
# =========================

def sub_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 Kanal 1", callback_data="join_1")],
        [InlineKeyboardButton("📢 Kanal 2", callback_data="join_2")],
        [InlineKeyboardButton("📢 Kanal 3", callback_data="join_3")],
        [InlineKeyboardButton("📢 Kinorix (Kanal 4)", url="https://t.me/kinorix_uz")],
        [InlineKeyboardButton("✅ Obuna bo‘ldim", callback_data="check_sub")]
    ])

TEXT_SUB = """
❗ Botdan foydalanish uchun quyidagi kanallarga obuna bo‘ling:

📌 Kanal 1, 2, 3 — join request yuboring  
📌 Kanal 4 — oddiy kirib OBUNA bo‘ling  

Keyin “Obuna bo‘ldim” tugmasini bosing.
"""

# =========================
# CHECK SUB
# =========================

async def check_subscriptions(user_id, bot):

    all_channels = PRIVATE_CHANNELS + [PUBLIC_CHANNEL]

    for channel in all_channels:
        try:
            member = await bot.get_chat_member(channel, user_id)
            if member.status not in ["member", "administrator", "creator"]:
                return False
        except:
            return False

    return True

# =========================
# START
# =========================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.effective_user.id

    if user_id not in users:
        users.add(user_id)
        await context.bot.send_message(ADMIN_ID, f"🆕 User: {user_id}")

    if not await check_subscriptions(user_id, context.bot):
        await update.message.reply_text(TEXT_SUB, reply_markup=sub_menu())
        return

    await update.message.reply_text(
        "🎬 Kino kodini kiriting:",
        reply_markup=get_menu(user_id)
    )

# =========================
# BUTTONS
# =========================

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id

    # JOIN REQUESTS
    if query.data == "join_1":
        link = await context.bot.create_chat_invite_link(
            PRIVATE_CHANNELS[0],
            creates_join_request=True
        )
        await query.message.reply_text(link.invite_link)

    if query.data == "join_2":
        link = await context.bot.create_chat_invite_link(
            PRIVATE_CHANNELS[1],
            creates_join_request=True
        )
        await query.message.reply_text(link.invite_link)

    if query.data == "join_3":
        link = await context.bot.create_chat_invite_link(
            PRIVATE_CHANNELS[2],
            creates_join_request=True
        )
        await query.message.reply_text(link.invite_link)

    # CHECK SUB
    if query.data == "check_sub":
        if await check_subscriptions(user_id, context.bot):
            await query.message.reply_text("✅ Obuna tasdiqlandi")
            await query.message.reply_text("🎬 Kino kodini kiriting:")
        else:
            await query.message.reply_text("❌ Hali ham obuna emassiz", reply_markup=sub_menu())

# =========================
# TEXT HANDLER
# =========================

async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.effective_user.id
    text = update.message.text

    if not await check_subscriptions(user_id, context.bot):
        await update.message.reply_text(TEXT_SUB, reply_markup=sub_menu())
        return

    # ADMIN
    if user_id == ADMIN_ID:

        if text == "➕ Kino qo‘shish":
            user_state[user_id] = "code"
            await update.message.reply_text("🎬 Kod kiriting:")
            return

        if text == "📊 Statistika":
            await update.message.reply_text(
                f"📊 Statistika\n👥 {len(users)}\n🎬 {len(movies)}"
            )
            return

        if user_state.get(user_id) == "code":
            context.user_data["code"] = text
            user_state[user_id] = "video"
            await update.message.reply_text("🎥 Video yuboring")
            return

    # USER MOVIE
    if text in movies:
        await update.message.reply_video(movies[text])
    elif text != "🎬 Kod kiritish":
        await update.message.reply_text("❌ Kod topilmadi")

# =========================
# VIDEO HANDLER
# =========================

async def video_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.effective_user.id

    if user_id != ADMIN_ID:
        return

    if user_state.get(user_id) != "video":
        return

    code = context.user_data.get("code")
    video = update.message.video or update.message.document

    if not video:
        await update.message.reply_text("❌ Video topilmadi")
        return

    movies[code] = video.file_id
    save_movies(movies)

    user_state[user_id] = None

    await update.message.reply_text(f"✅ Qo‘shildi: {code}")

# =========================
# RUN
# =========================

app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(button_handler))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle))
app.add_handler(MessageHandler(filters.VIDEO | filters.Document.VIDEO, video_handler))

print("Bot ishlayapti...")
app.run_polling()

import os, secrets
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes, ConversationHandler
)
from db import init_db, conn, get_user, now, add_balance, add_tx

TOKEN = "9236730191:AAEVlnQFs8X01sIrej47AvUeCXe0xkMl1iY"
ADMIN_ID = 8697347468
SUPPORT_USERNAME = "@awetfsehaye1"
WEBAPP_URL = "https://awetfsehaye21-gif.github.io/ad-etb-bot/"
CHANNEL = "https://t.me/AD_ETB_BERR"

W_METHOD, W_ACC, W_NAME = range(3)

def ensure_user(u):
    c = conn()
    r = c.execute("SELECT * FROM users WHERE tg_id=?", (u.id,)).fetchone()
    if not r:
        code = secrets.token_hex(4)
        c.execute(
            "INSERT INTO users(tg_id, username, first_name, invite_code, created_at) VALUES(?,?,?,?,?)",
            (u.id, u.username or "", u.first_name or "", code, now())
        )
        c.commit()
    c.close()

def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📱 Open App", web_app=WebAppInfo(url=WEBAPP_URL))],
        [InlineKeyboardButton("📢 Join Channel", url=CHANNEL),
         InlineKeyboardButton("👥 Invite", callback_data="invite")],
        [InlineKeyboardButton("💰 ሂሳቤ", callback_data="balance"),
         InlineKeyboardButton("💸 Withdraw", callback_data="withdraw")],
        [InlineKeyboardButton("☎️ Support", callback_data="support")]
    ])

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    ensure_user(u)
    if ctx.args:
        code = ctx.args[0]
        c = conn()
        inviter = c.execute("SELECT * FROM users WHERE invite_code=?", (code,)).fetchone()
        me = c.execute("SELECT * FROM users WHERE tg_id=?", (u.id,)).fetchone()
        if inviter and inviter["tg_id"] != u.id and not me["invited_by"]:
            c.execute("UPDATE users SET invited_by=? WHERE tg_id=?", (inviter["tg_id"], u.id))
            c.execute("UPDATE users SET referrals = referrals + 1, balance = balance + 100 WHERE tg_id=?",
                      (inviter["tg_id"],))
            c.commit()
        c.close()

    username = f"@{u.username}" if u.username else u.first_name
    await update.message.reply_text(
        f"👋 <b>እንኳን ደህና መጣህ {username}!</b>\n\n"
        f"💰 Earn by watching ads\n"
        f"🎁 Invite friends & earn 100 Birr\n"
        f"💸 Withdraw to Telebirr/CBE\n\n"
        f"👇 Tap <b>Open App</b> to get started!",
        parse_mode="HTML",
        reply_markup=main_menu()
    )

async def cb_menu(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await q.edit_message_text("ምን ማድረግ ትፈልጋለህ?", reply_markup=main_menu())

async def cb_balance(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    u = get_user(q.from_user.id)
    await q.edit_message_text(
        f"💰 <b>Balance:</b> {u['balance']:.2f} ETB\n"
        f"🎯 <b>Tasks Done:</b> {u['tasks_done']}\n"
        f"👥 <b>Referrals:</b> {u['referrals']}/10\n"
        f"🎁 <b>Invite code:</b> <code>{u['invite_code']}</code>\n\n"
        f"⚠️ Withdraw requires 10 referrals + 2500 ETB",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 ወደ ኋላ", callback_data="menu")]])
    )

async def cb_invite(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    u = get_user(q.from_user.id)
    bot_username = (await ctx.bot.get_me()).username
    link = f"https://t.me/{bot_username}?start={u['invite_code']}"
    await q.edit_message_text(
        f"🎁 <b>Invite Friends</b>\n\n"
        f"<code>{link}</code>\n\n"
        f"👥 የተጋበዙ: {u['referrals']}/10\n"
        f"💰 +100 ብር ለእያንዳንዱ ጓደኛ",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 ወደ ኋላ", callback_data="menu")]])
    )

async def cb_support(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await q.edit_message_text(
        f"☎️ <b>Support</b>\n\n👤 {SUPPORT_USERNAME}",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 ወደ ኋላ", callback_data="menu")]])
    )

async def cb_withdraw(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    u = get_user(q.from_user.id)
    if u["referrals"] < 10:
        await q.edit_message_text(
            f"❌ Withdrawal ለማድረግ ቢያንስ 10 ሰው መጋበዝ አለብህ።\n\n👥 የተጋበዙ: {u['referrals']}/10",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 ወደ ኋላ", callback_data="menu")]])
        )
        return
    if u["balance"] < 2500:
        await q.edit_message_text(
            f"❌ ዝቅተኛ መጠን: 2500 ETB\n💰 Balance: {u['balance']:.2f} ETB",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 ወደ ኋላ", callback_data="menu")]])
        )
        return
    await q.edit_message_text(
        "💸 <b>Withdraw</b>\n\nየክፍያ ዘዴ ምረጥ፦",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("📱 Telebirr", callback_data="w_telebirr")],
            [InlineKeyboardButton("🏦 CBE", callback_data="w_cbe")],
            [InlineKeyboardButton("🔙 ወደ ኋላ", callback_data="menu")]
        ])
    )

async def w_telebirr(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    ctx.user_data["w_method"] = "Telebirr"
    await q.edit_message_text("📱 <b>Telebirr</b>\n\nስልክ ቁጥር ጻፍ (+251...)፦", parse_mode="HTML")
    return W_ACC

async def w_cbe(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    ctx.user_data["w_method"] = "CBE"
    await q.edit_message_text("🏦 <b>CBE</b>\n\nየ1000 አካውንት ቁጥር ጻፍ፦", parse_mode="HTML")
    return W_ACC

async def w_acc(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["w_account"] = update.message.text.strip()
    await update.message.reply_text("👤 ሙሉ ስም ጻፍ፦")
    return W_NAME

async def w_name(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    full_name = update.message.text.strip()
    method = ctx.user_data["w_method"]
    account = ctx.user_data["w_account"]
    tg_id = update.effective_user.id
    u = get_user(tg_id)
    c = conn()
    c.execute("INSERT INTO withdrawals(tg_id, amount, method, account, full_name, created_at) VALUES(?,?,?,?,?,?)",
              (tg_id, u["balance"], method, account, full_name, now()))
    wd_id = c.execute("SELECT last_insert_rowid()").fetchone()[0]
    c.execute("UPDATE users SET balance = 0 WHERE tg_id=?", (tg_id,))
    c.commit()
    c.close()
    await update.message.reply_text("✅ ጥያቄ ተልኳል! እናመሰግናለን! 🙏")
    await ctx.bot.send_message(
        ADMIN_ID,
        f"💸 <b>የወጪ ጥያቄ</b>\nID: <code>{wd_id}</code>\nUser: <code>{tg_id}</code>\nMethod: {method}\nAccount: <code>{account}</code>\nName: {full_name}\nAmount: {u['balance']:.2f} ETB",
        parse_mode="HTML"
    )
    ctx.user_data.clear()
    return ConversationHandler.END

async def cancel(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data.clear()
    await update.message.reply_text("ተቋርጧል።", reply_markup=main_menu())
    return ConversationHandler.END

async def admin_balance(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not ctx.args:
        await update.message.reply_text("አጠቃቀም: /addbalance USER_ID AMOUNT")
        return
    uid = int(ctx.args[0])
    amt = float(ctx.args[1])
    add_balance(uid, amt)
    await update.message.reply_text(f"✅ {uid} ላይ {amt} ETB ተጨምሯል።")

def main():
    init_db()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(ConversationHandler(
        entry_points=[
            CallbackQueryHandler(w_telebirr, pattern="^w_telebirr$"),
            CallbackQueryHandler(w_cbe, pattern="^w_cbe$"),
        ],
        states={
            W_ACC: [MessageHandler(filters.TEXT & ~filters.COMMAND, w_acc)],
            W_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, w_name)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    ))
    app.add_handler(CallbackQueryHandler(cb_balance, pattern="^balance$"))
    app.add_handler(CallbackQueryHandler(cb_menu, pattern="^menu$"))
    app.add_handler(CallbackQueryHandler(cb_invite, pattern="^invite$"))
    app.add_handler(CallbackQueryHandler(cb_withdraw, pattern="^withdraw$"))
    app.add_handler(CallbackQueryHandler(cb_support, pattern="^support$"))
    app.add_handler(CommandHandler("addbalance", admin_balance))

    print("Bot ተጀምሯል ✅")
    app.run_polling()

if __name__ == "__main__":
    main()

import os
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from app import init_db, db, make_seo

TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        'Welcome to HAMROON Growth Bot 🎬\n\n'
        'Commands:\n/seo your video topic — create title, description and tags\n'
        '/idea your content idea — save an idea\n'
        '/ideas — show saved ideas\n/stats — show totals you have logged\n/help — commands\n\n'
        'This bot supports real audience growth. It does not create fake views, likes or subscribers.'
    )

async def seo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    topic = ' '.join(context.args).strip()
    if not topic:
        await update.message.reply_text('Usage: /seo funny New Year scooter meme')
        return
    result = make_seo(topic)
    await update.message.reply_text(f"TITLE\n{result['title']}\n\nDESCRIPTION\n{result['description']}\n\nTAGS\n{result['tags']}")

async def idea(update: Update, context: ContextTypes.DEFAULT_TYPE):
    value = ' '.join(context.args).strip()
    if not value:
        await update.message.reply_text('Usage: /idea Add a funny Hyderabad traffic meme')
        return
    with db() as con: con.execute('INSERT INTO ideas(idea) VALUES(?)', (value[:300],))
    await update.message.reply_text('Idea saved in HAMROON dashboard. ✅')

async def ideas(update: Update, context: ContextTypes.DEFAULT_TYPE):
    with db() as con: rows = con.execute("SELECT id,idea,status FROM ideas ORDER BY id DESC LIMIT 15").fetchall()
    if not rows:
        await update.message.reply_text('No ideas saved yet. Use /idea followed by your idea.')
        return
    await update.message.reply_text('\n'.join(f"{r['id']}. [{r['status']}] {r['idea']}" for r in rows))

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    with db() as con:
        row = con.execute('SELECT COUNT(*) videos, COALESCE(SUM(views),0) views, COALESCE(SUM(likes),0) likes, COALESCE(SUM(subscribers),0) subs FROM videos').fetchone()
    await update.message.reply_text(f"HAMROON logged stats\nVideos: {row['videos']}\nViews: {row['views']:,}\nLikes: {row['likes']:,}\nSubscribers gained (logged): {row['subs']:,}\n\nAdd performance in the web dashboard to update these totals.")

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)

def main():
    if not TOKEN:
        raise SystemExit('Set TELEGRAM_BOT_TOKEN in your .env file first.')
    init_db()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler('start', start))
    app.add_handler(CommandHandler('seo', seo))
    app.add_handler(CommandHandler('idea', idea))
    app.add_handler(CommandHandler('ideas', ideas))
    app.add_handler(CommandHandler('stats', stats))
    app.add_handler(CommandHandler('help', help_cmd))
    print('HAMROON Telegram bot is running with long polling...')
    app.run_polling()

if __name__ == '__main__':
    main()

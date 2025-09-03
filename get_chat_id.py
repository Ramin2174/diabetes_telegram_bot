# -*- coding: utf-8 -*-
import logging
import asyncio
from telegram import Update, Bot
from telegram.ext import Application, CommandHandler, CallbackContext

# --- Variables ---
TG_BOT_TOKEN = "8122694426:AAEAWXFfRoYaKHMZw1K6bgfC-l3nDBFE7F0"

# --- Logger ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
)
log = logging.getLogger(__name__)

# --- Bot Functions ---
async def start(update: Update, context: CallbackContext) -> None:
    """This function replies with the user's chat ID."""
    user = update.effective_user
    chat_id = user.id
    log.info(f"Received /start command from user {user.username} (ID: {chat_id}).")
    
    await update.message.reply_text(f"Your Chat ID is: `{chat_id}`\n\nPlease copy this ID and paste it back to me.")

def main() -> None:
    """Run the bot."""
    log.info("Starting bot to get chat ID...")
    
    application = Application.builder().token(TG_BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    log.info("Added /start handler.")

    log.info("Bot is running (polling)...")
    application.run_polling()


if __name__ == "__main__":
    main()


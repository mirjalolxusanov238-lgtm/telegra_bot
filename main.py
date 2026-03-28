import os
import logging
from google import genai
from google.genai import types
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

client = genai.Client(api_key=GEMINI_API_KEY)

SYSTEM_INSTRUCTION = (
    "You are a helpful, friendly, and knowledgeable assistant. "
    "Answer the user's questions clearly and concisely. "
    "If you don't know something, say so honestly."
)

chat_sessions: dict[int, list] = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    chat_id = update.effective_chat.id
    chat_sessions[chat_id] = []
    await update.message.reply_text(
        f"Hi {user.first_name}! I'm your AI assistant powered by Google Gemini. "
        f"Ask me anything and I'll do my best to help!\n\n"
        "Commands:\n"
        "/start - Start a new conversation\n"
        "/clear - Clear conversation history\n"
        "/help - Show this help message"
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "I'm an AI assistant powered by Google Gemini.\n\n"
        "Commands:\n"
        "/start - Start a new conversation\n"
        "/clear - Clear conversation history\n"
        "/help - Show this help message\n\n"
        "Just send me any message and I'll respond!"
    )

async def clear(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    chat_sessions[chat_id] = []
    await update.message.reply_text("Conversation history cleared! Start fresh with /start")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    user_text = update.message.text
    
    if chat_id not in chat_sessions:
        chat_sessions[chat_id] = []
    
    await context.bot.send_chat_action(chat_id=chat_id, action="typing")
    
    try:
        history = chat_sessions[chat_id]
        history.append(types.Content(role="user", parts=[types.Part(text=user_text)]))
        
        response = client.models.generate_content(
            model="gemini-1.5-flash",
            contents=history,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                max_output_tokens=2048,
            ),
        )
        
        reply = response.text
        history.append(types.Content(role="model", parts=[types.Part(text=reply)]))
        
        if len(history) > 40:
            chat_sessions[chat_id] = history[-40:]
        
        await update.message.reply_text(reply)
    except Exception as e:
        logger.error(f"Error calling Gemini: {e}")
        await update.message.reply_text(
            "Sorry, I encountered an error while processing your request. Please try again."
        )

def main() -> None:
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("clear", clear))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    logger.info("Bot is running...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()

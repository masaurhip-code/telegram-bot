import os
import requests
from telebot import TeleBot

BOT_TOKEN = os.getenv("BOT_TOKEN")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

bot = TeleBot(BOT_TOKEN)

MODEL = "deepseek/deepseek-r1-0528:free"

def ask_ai(prompt):
    url = "https://openrouter.ai/api/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }

    data = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You are a helpful AI Telegram assistant."
            },
            {
                "role": "user",
                "content": prompt
            }
        ]
    }

    r = requests.post(url, headers=headers, json=data)

    if r.status_code == 200:
        return r.json()["choices"][0]["message"]["content"]

    return "AI Error!"

@bot.message_handler(commands=['start'])
def start(message):
    bot.reply_to(
        message,
        "🤖 AI Bot Online!\n\nMujhse kuch bhi pucho."
    )

@bot.message_handler(func=lambda message: True)
def chat(message):
    reply = ask_ai(message.text)
    bot.reply_to(message, reply)

print("AI Bot Running...")
bot.infinity_polling()

from telebot import TeleBot

TOKEN = "8639056801:AAHfd-tnxmOvNdNWp8TEY4Kqeayy6CSAkdE"

bot = TeleBot(TOKEN)

@bot.message_handler(commands=['start'])
def start(msg):
    bot.reply_to(msg, "Bot working hai 🔥")

bot.infinity_polling()

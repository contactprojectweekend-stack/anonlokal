import telebot

# ================= CONFIGURATION =================
# Token bot Anda (sudah dimasukkan langsung agar tidak error NoneType)
TOKEN = "8986282615:AAE9zWcjlamwpfx_JXfQr3kP0aETqcuQHp4"
ADMIN_PASSWORD = "Indonesi4"
# =================================================

# Inisialisasi Bot Telegram
bot = telebot.TeleBot(TOKEN)

# Handler untuk perintah /start
@bot.message_handler(commands=['start'])
def send_welcome(message):
    bot.reply_to(message, "Halo! Bot Anda sudah aktif dan terhubung dengan baik! 🚀")

# Handler untuk pesan teks biasa (opsional, untuk tes respon)
@bot.message_handler(func=lambda message: True)
def echo_all(message):
    bot.reply_to(message, f"Pesan diterima: {message.text}")

# Menjalankan bot secara terus-menerus
if __name__ == '__main__':
    print("Bot sedang berjalan dan siap menerima pesan...")
    bot.infinity_polling()

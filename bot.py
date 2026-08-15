import telebot
from telebot import types

# ================= CONFIGURATION =================
TOKEN = "8986282615:AAE9zWcjlamwpfx_JXfQr3kP0aETqcuQHp4"
# =================================================

bot = telebot.TeleBot(TOKEN)

# Penyimpanan status pengguna secara sementara (di memori RAM)
# Format: { user_id: partner_id }
active_chats = {} 
# Daftar tunggu pengguna yang sedang mencari partner
waiting_queue = []

# --- MENU UTAMA ---
def main_menu_markup():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn_search = types.KeyboardButton("🔍 Cari Partner")
    markup.add(btn_search)
    return markup

# --- COMMAND /START ---
@bot.message_handler(commands=['start'])
def send_welcome(message):
    user_id = message.from_user.id
    # Bersihkan sesi jika sebelumnya sedang aktif/menunggu
    if user_id in active_chats:
        partner_id = active_chats[user_id]
        end_chat(user_id, partner_id, "Sesi direset karena Anda menekan /start.")
    if user_id in waiting_queue:
        waiting_queue.remove(user_id)

    welcome_text = (
        "👋 Selamat datang di **Anonymous Random Chat Bot**!\n\n"
        "Fitur tersedia:\n"
        "• Temukan teman ngobrol secara rahasia dan anonim.\n"
        "• Kirim pesan teks, foto, atau stiker tanpa diketahui identitas asli.\n\n"
        "Tekan tombol di bawah untuk mulai mencari partner!"
    )
    bot.send_message(message.chat.id, welcome_text, parse_mode="Markdown", reply_markup=main_menu_markup())

# --- TOMBOL / PERINTAH CARI PARTNER ---
@bot.message_handler(func=lambda message: message.text == "🔍 Cari Partner" or message.text == "/search")
def search_partner(message):
    user_id = message.from_user.id

    # Cek jika pengguna sudah ada di dalam chat aktif
    if user_id in active_chats:
        bot.reply_to(message, "⚠️ Anda sedang berada dalam sesi chat aktif! Ketik /stop untuk mengakhiri.")
        return

    # Cek jika pengguna sudah ada di antrean
    if user_id in waiting_queue:
        bot.reply_to(message, "⏳ Anda sudah ada di dalam antrean. Mohon tunggu sebentar sedang mencari partner...")
        return

    # Jika ada orang lain yang sedang menunggu di antrean
    if waiting_queue:
        partner_id = waiting_queue.pop(0) # Ambil orang pertama di antrean
        
        # Hubungkan keduanya
        active_chats[user_id] = partner_id
        active_chats[partner_id] = user_id

        # Buat tombol khusus untuk keluar chat
        stop_markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        stop_markup.add(types.KeyboardButton("❌ Keluar Chat (/stop)"))

        bot.send_message(user_id, "🎉 **Partner ditemukan!** Silakan mulai percakapan secara anonim.", parse_mode="Markdown", reply_markup=stop_markup)
        bot.send_message(partner_id, "🎉 **Partner ditemukan!** Silakan mulai percakapan secara anonim.", parse_mode="Markdown", reply_markup=stop_markup)

    else:
        # Masukkan ke antrean tunggu
        waiting_queue.append(user_id)
        
        stop_queue_markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        stop_queue_markup.add(types.KeyboardButton("❌ Batalkan Pencarian"))
        
        bot.send_message(user_id, "🔍 Sedang mencari partner lain yang online... Mohon tunggu ya.", reply_markup=stop_queue_markup)

# --- TOMBOL / PERINTAH STOP / BATAL ---
@bot.message_handler(func=lambda message: message.text in ["❌ Keluar Chat (/stop)", "❌ Batalkan Pencarian"] or message.text == "/stop")
def stop_chat_handler(message):
    user_id = message.from_user.id

    # Jika sedang di antrean tunggu
    if user_id in waiting_queue:
        waiting_queue.remove(user_id)
        bot.send_message(user_id, "❌ Pencarian dibatalkan.", reply_markup=main_menu_markup())
        return

    # Jika sedang dalam sesi aktif
    if user_id in active_chats:
        partner_id = active_chats[user_id]
        end_chat(user_id, partner_id, "❌ Partner telah meninggalkan percakapan.")
    else:
        bot.reply_to(message, "Anda sedang tidak berada dalam sesi chat apapun.", reply_markup=main_menu_markup())

# Fungsi pembantu untuk mengakhiri sesi chat antar dua user
def end_chat(user1, user2, reason):
    if user1 in active_chats:
        del active_chats[user1]
    if user2 in active_chats:
        del active_chats[user2]

    try:
        bot.send_message(user1, reason, reply_markup=main_menu_markup())
    except:
        pass
    
    try:
        bot.send_message(user2, reason, reply_markup=main_menu_markup())
    except:
        pass

# --- MENERUSKAN PESAN (RELAY CHAT) ---
@bot.message_handler(func=lambda message: True, content_types=['text', 'photo', 'sticker', 'video', 'document', 'audio', 'voice'])
def relay_message(message):
    user_id = message.from_user.id

    # Cek apakah pengirim sedang berada dalam sesi chat aktif
    if user_id in active_chats:
        partner_id = active_chats[user_id]
        
        # Abaikan jika pesan berupa perintah teks kontrol khusus
        if message.text in ["🔍 Cari Partner", "❌ Keluar Chat (/stop)", "❌ Batalkan Pencarian", "/start", "/stop", "/search"]:
            return

        try:
            # Meneruskan pesan apa pun (teks, foto, stiker, dll) ke partner secara anonim
            bot.copy_message(chat_id=partner_id, from_chat_id=user_id, message_id=message.message_id)
        except Exception as e:
            bot.send_message(user_id, "⚠️ Gagal mengirim pesan ke partner.")
    else:
        # Jika tidak sedang dalam chat dan mengetik sembarang
        bot.reply_to(message, "Gunakan tombol **🔍 Cari Partner** di bawah untuk mulai mengobrol!", parse_mode="Markdown", reply_markup=main_menu_markup())

# --- MENJALANKAN BOT ---
if __name__ == '__main__':
    print("Bot Anonymous Chat sedang berjalan...")
    bot.infinity_polling()

import telebot
from telebot import types

# ================= CONFIGURATION =================
TOKEN = "8986282615:AAE9zWcjlamwpfx_JXfQr3kP0aETqcuQHp4"
# =================================================

bot = telebot.TeleBot(TOKEN)

# Penyimpanan data (di memori RAM)
# Format: { user_id: { "gender": "Laki-laki", "target": "Perempuan" } }
user_preferences = {}

# Format: { user_id: partner_id }
active_chats = {} 

# Antrean tunggu berdasarkan target preferensi
# Contoh struktur: waiting_queue = [ { "user_id": 123, "gender": "Laki-laki", "target": "Perempuan" }, ... ]
waiting_queue = []

# --- MENU UTAMA ---
def main_menu_markup(user_id):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    
    # Ambil preferensi user atau tampilkan default
    pref = user_preferences.get(user_id, {"gender": "Belum diatur", "target": "Semua"})
    
    btn_search = types.KeyboardButton("🔍 Cari Partner")
    btn_settings = types.KeyboardButton(f"⚙️ Gender: {pref['gender']} ➡️ {pref['target']}")
    
    markup.add(btn_search, btn_settings)
    return markup

# --- COMMAND /START ---
@bot.message_handler(commands=['start'])
def send_welcome(message):
    user_id = message.from_user.id
    
    # Bersihkan sesi jika sebelumnya aktif/menunggu
    if user_id in active_chats:
        partner_id = active_chats[user_id]
        end_chat(user_id, partner_id, "Sesi direset karena Anda menekan /start.")
    
    # Hapus dari antrean jika ada
    global waiting_queue
    waiting_queue = [item for item in waiting_queue if item["user_id"] != user_id]

    # Inisialisasi default preference jika belum ada
    if user_id not in user_preferences:
        user_preferences[user_id] = {"gender": "👤 Netral", "target": "🌍 Semua"}

    welcome_text = (
        "👋 Selamat datang di **Anonymous Random Chat Bot**!\n\n"
        "✨ **Fitur Baru:** Atur gender Anda dan siapa yang ingin Anda cari menggunakan tombol di bawah sebelum mencari partner.\n\n"
        "Tekan tombol **🔍 Cari Partner** untuk mulai!"
    )
    bot.send_message(message.chat.id, welcome_text, parse_mode="Markdown", reply_markup=main_menu_markup(user_id))

# --- PENGATURAN GENDER (SETTINGS) ---
@bot.message_handler(func=lambda message: message.text and message.text.startswith("⚙️ Gender:"))
def open_gender_settings(message):
    user_id = message.from_user.id
    if user_id in active_chats:
        bot.reply_to(message, "⚠️ Anda sedang dalam sesi chat aktif! Selesaikan dulu dengan /stop.")
        return

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("👨 Laki-laki", callback_data="set_gender_male"),
        types.InlineKeyboardButton("👩 Perempuan", callback_data="set_gender_female"),
        types.InlineKeyboardButton("👤 Netral/Lainnya", callback_data="set_gender_neutral")
    )
    bot.send_message(message.chat.id, "📌 **Langkah 1/2:** Pilih *gender Anda* saat ini:", parse_mode="Markdown", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("set_gender_"))
def callback_set_gender(call):
    user_id = call.from_user.id
    gender_map = {
        "set_gender_male": "👨 Laki-laki",
        "set_gender_female": "👩 Perempuan",
        "set_gender_neutral": "👤 Netral"
    }
    selected_gender = gender_map.get(call.data, "👤 Netral")
    
    if user_id not in user_preferences:
        user_preferences[user_id] = {}
    user_preferences[user_id]["gender"] = selected_gender

    # Lanjut ke pilihan target pasangan
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("👨 Cari Laki-laki", callback_data="set_target_male"),
        types.InlineKeyboardButton("👩 Cari Perempuan", callback_data="set_target_female"),
        types.InlineKeyboardButton("🌍 Cari Semua (Bebas)", callback_data="set_target_all")
    )
    bot.edit_message_text("📌 **Langkah 2/2:** Siapa *gender partner* yang ingin Anda cari?", 
                          chat_id=call.message.chat.id, 
                          message_id=call.message.message_id, 
                          parse_mode="Markdown", 
                          reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("set_target_"))
def callback_set_target(call):
    user_id = call.from_user.id
    target_map = {
        "set_target_male": "👨 Laki-laki",
        "set_target_female": "👩 Perempuan",
        "set_target_all": "🌍 Semua"
    }
    selected_target = target_map.get(call.data, "🌍 Semua")
    
    if user_id not in user_preferences:
        user_preferences[user_id] = {"gender": "👤 Netral"}
    user_preferences[user_id]["target"] = selected_target

    pref = user_preferences[user_id]
    
    bot.edit_message_text(f"✅ **Pengaturan Disimpan!**\n\nGender Anda: **{pref['gender']}**\nTarget Cari: **{pref['target']}**", 
                          chat_id=call.message.chat.id, 
                          message_id=call.message.message_id, 
                          parse_mode="Markdown")
    
    # Kirim ulang menu utama dengan update teks tombol settings
    bot.send_message(user_id, "Silakan tekan tombol di bawah untuk mulai mencari:", reply_markup=main_menu_markup(user_id))

# --- CARI PARTNER BERDASARKAN FILTER ---
@bot.message_handler(func=lambda message: message.text == "🔍 Cari Partner" or message.text == "/search")
def search_partner(message):
    user_id = message.from_user.id

    if user_id in active_chats:
        bot.reply_to(message, "⚠️ Anda sedang berada dalam sesi chat aktif! Ketik /stop untuk mengakhiri.")
        return

    # Pastikan user sudah set preferensi
    if user_id not in user_preferences:
        user_preferences[user_id] = {"gender": "👤 Netral", "target": "🌍 Semua"}

    my_gender = user_preferences[user_id]["gender"]
    my_target = user_preferences[user_id]["target"]

    global waiting_queue
    # Cek apakah user sudah ada di antrean
    if any(item["user_id"] == user_id for item in waiting_queue):
        bot.reply_to(message, "⏳ Anda sudah ada di dalam antrean pencarian...")
        return

    # Cari partner yang cocok di antrean
    # Syarat cocok:
    # 1. Partner punya target yang cocok dengan gender saya (atau target partner == "🌍 Semua")
    # 2. Saya punya target yang cocok dengan gender partner (atau target saya == "🌍 Semua")
    matched_index = -1
    for index, p in enumerate(waiting_queue):
        p_id = p["user_id"]
        p_gender = p["gender"]
        p_target = p["target"]

        # Validasi kecocokan dua arah
        is_p_want_me = (p_target == "🌍 Semua" or p_target == my_gender)
        is_i_want_p = (my_target == "🌍 Semua" or my_target == p_gender)

        if is_p_want_me and is_i_want_p:
            matched_index = index
            break

    if matched_index != -1:
        # Ambil partner dari antrean
        partner_data = waiting_queue.pop(matched_index)
        partner_id = partner_data["user_id"]

        # Hubungkan
        active_chats[user_id] = partner_id
        active_chats[partner_id] = user_id

        stop_markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        stop_markup.add(types.KeyboardButton("❌ Keluar Chat (/stop)"))

        bot.send_message(user_id, "🎉 **Partner ditemukan!** Silakan mulai percakapan secara anonim.", parse_mode="Markdown", reply_markup=stop_markup)
        bot.send_message(partner_id, "🎉 **Partner ditemukan!** Silakan mulai percakapan secara anonim.", parse_mode="Markdown", reply_markup=stop_markup)

    else:
        # Masukkan ke antrean
        waiting_queue.append({"user_id": user_id, "gender": my_gender, "target": my_target})
        
        stop_queue_markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        stop_queue_markup.add(types.KeyboardButton("❌ Batalkan Pencarian"))
        
        bot.send_message(user_id, "🔍 Sedang mencari partner yang sesuai preferensi... Mohon tunggu ya.", reply_markup=stop_queue_markup)

# --- TOMBOL / PERINTAH STOP / BATAL ---
@bot.message_handler(func=lambda message: message.text in ["❌ Keluar Chat (/stop)", "❌ Batalkan Pencarian"] or message.text == "/stop")
def stop_chat_handler(message):
    user_id = message.from_user.id
    global waiting_queue

    # Hapus dari antrean jika sedang mencari
    in_queue = any(item["user_id"] == user_id for item in waiting_queue)
    if in_queue:
        waiting_queue = [item for item in waiting_queue if item["user_id"] != user_id]
        bot.send_message(user_id, "❌ Pencarian dibatalkan.", reply_markup=main_menu_markup(user_id))
        return

    # Jika sedang dalam sesi aktif
    if user_id in active_chats:
        partner_id = active_chats[user_id]
        end_chat(user_id, partner_id, "❌ Partner telah meninggalkan percakapan.")
    else:
        bot.reply_to(message, "Anda sedang tidak berada dalam sesi chat apapun.", reply_markup=main_menu_markup(user_id))

def end_chat(user1, user2, reason):
    if user1 in active_chats:
        del active_chats[user1]
    if user2 in active_chats:
        del active_chats[user2]

    try:
        bot.send_message(user1, reason, reply_markup=main_menu_markup(user1))
    except:
        pass
    
    try:
        bot.send_message(user2, reason, reply_markup=main_menu_markup(user2))
    except:
        pass

# --- MENERUSKAN PESAN (RELAY CHAT) ---
@bot.message_handler(func=lambda message: True, content_types=['text', 'photo', 'sticker', 'video', 'document', 'audio', 'voice'])
def relay_message(message):
    user_id = message.from_user.id

    if user_id in active_chats:
        partner_id = active_chats[user_id]
        
        if message.text and (message.text.startswith("⚙️ Gender:") or message.text in ["🔍 Cari Partner", "❌ Keluar Chat (/stop)", "❌ Batalkan Pencarian", "/start", "/stop", "/search"]):
            return

        try:
            bot.copy_message(chat_id=partner_id, from_chat_id=user_id, message_id=message.message_id)
        except Exception:
            bot.send_message(user_id, "⚠️ Gagal mengirim pesan ke partner.")
    else:
        bot.reply_to(message, "Atur gender atau klik **🔍 Cari Partner** untuk mulai mengobrol!", parse_mode="Markdown", reply_markup=main_menu_markup(user_id))

# --- MENJALANKAN BOT ---
if __name__ == '__main__':
    print("Bot Anonymous Chat dengan Filter Gender sedang berjalan...")
    bot.infinity_polling()

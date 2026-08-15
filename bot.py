import telebot
from telebot import types

# ================= CONFIGURATION =================
TOKEN = "8986282615:AAE9zWcjlamwpfx_JXfQr3kP0aETqcuQHp4"
ADMIN_PASSWORD = "adminsecretpassword"  # Ubah password admin sesuai keinginan
# =================================================

bot = telebot.TeleBot(TOKEN)

# Penyimpanan data (di memori RAM)
user_preferences = {}
active_chats = {} 
waiting_queue = []

# Log aktivitas & Arsip untuk Admin
admin_sessions = {}
media_archives = [] # Menyimpan data pesan untuk dilihat admin: [{type, sender, file_id, text, partner}]

# --- MENU UTAMA ---
def main_menu_markup(user_id):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    pref = user_preferences.get(user_id, {"gender": "👤 Netral", "target": "🌍 Semua"})
    
    btn_search = types.KeyboardButton("🔍 Cari Partner")
    btn_settings = types.KeyboardButton(f"⚙️ Gender: {pref['gender']} ➡️ {pref['target']}")
    
    markup.add(btn_search, btn_settings)
    return markup

def chat_menu_markup():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        types.KeyboardButton("📷 Kirim Foto/Media"),
        types.KeyboardButton("❌ Keluar Chat (/stop)")
    )
    return markup

# --- COMMAND /START ---
@bot.message_handler(commands=['start'])
def send_welcome(message):
    user_id = message.from_user.id
    
    if user_id in active_chats:
        partner_id = active_chats[user_id]
        end_chat(user_id, partner_id, "Sesi direset karena Anda menekan /start.")
    
    global waiting_queue
    waiting_queue = [item for item in waiting_queue if item["user_id"] != user_id]

    if user_id not in user_preferences:
        user_preferences[user_id] = {"gender": "👤 Netral", "target": "🌍 Semua"}

    welcome_text = (
        "👋 Selamat datang di **Anonymous Random Chat Bot**!\n\n"
        "✨ Fitur:\n"
        "• Filter gender partner\n"
        "• Kirim foto/video (Normal, Sekali Lihat, Durasi 15/30 Detik)\n\n"
        "Tekan tombol di bawah untuk mulai!"
    )
    bot.send_message(message.chat.id, welcome_text, parse_mode="Markdown", reply_markup=main_menu_markup(user_id))

# --- FITUR LOGIN ADMIN ---
@bot.message_handler(commands=['admin'])
def admin_login_prompt(message):
    bot.reply_to(message, "🔐 Masukkan password admin dengan format:\n`/login <password>`", parse_mode="Markdown")

@bot.message_handler(commands=['login'])
def admin_login(message):
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        bot.reply_to(message, "⚠️ Format salah. Gunakan: `/login password_anda`", parse_mode="Markdown")
        return
    
    pwd = parts[1]
    if pwd == ADMIN_PASSWORD:
        admin_sessions[message.from_user.id] = True
        
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(
            types.InlineKeyboardButton("📊 Statistik Bot", callback_data="admin_stats"),
            types.InlineKeyboardButton("👁️ Lihat Arsip Chat & Media Pengguna", callback_data="admin_view_media"),
            types.InlineKeyboardButton("🚪 Logout Admin", callback_data="admin_logout")
        )
        bot.reply_to(message, "✅ **Login Admin Berhasil!** Pilih menu di bawah untuk memantau:", parse_mode="Markdown", reply_markup=markup)
    else:
        bot.reply_to(message, "❌ Password admin salah!")

@bot.callback_query_handler(func=lambda call: call.data.startswith("admin_"))
def admin_callback(call):
    user_id = call.from_user.id
    if user_id not in admin_sessions:
        bot.answer_callback_query(call.id, "Sesi admin berakhir.")
        return

    if call.data == "admin_stats":
        stats_text = (
            f"📊 **Statistik Bot Saat Ini:**\n"
            f"• Pengguna Terdaftar: {len(user_preferences)}\n"
            f"• Sesi Chat Aktif: {len(active_chats) // 2} pasang\n"
            f"• Antrean Cari Partner: {len(waiting_queue)} orang\n"
            f"• Total Arsip Pesan Tercatat: {len(media_archives)}"
        )
        bot.edit_message_text(stats_text, chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=call.message.reply_markup)
    
    elif call.data == "admin_view_media":
        if not media_archives:
            bot.answer_callback_query(call.id, "Belum ada arsip pesan/media.")
            return
        
        bot.send_message(user_id, "📂 **Menampilkan 5 Arsip Pesan Terakhir:**")
        for item in media_archives[-5:]:
            sender = item["sender"]
            m_type = item["type"]
            if m_type == 'text':
                bot.send_message(user_id, f"💬 **Teks dari `{sender}`:**\n{item['text']}", parse_mode="Markdown")
            elif m_type == 'photo':
                bot.send_photo(user_id, item['file_id'], caption=f"📷 **Foto dari `{sender}`** (Mode: {item['mode']})", parse_mode="Markdown")
            elif m_type == 'video':
                bot.send_video(user_id, item['file_id'], caption=f"🎥 **Video dari `{sender}`** (Mode: {item['mode']})", parse_mode="Markdown")
            else:
                bot.send_message(user_id, f"📁 Media lain (`{m_type}`) dari `{sender}`")
                
    elif call.data == "admin_logout":
        del admin_sessions[user_id]
        bot.edit_message_text("🚪 Anda telah keluar dari Panel Admin.", chat_id=call.message.chat.id, message_id=call.message.message_id)

# --- PENGATURAN GENDER ---
@bot.message_handler(func=lambda message: message.text and message.text.startswith("⚙️ Gender:"))
def open_gender_settings(message):
    user_id = message.from_user.id
    if user_id in active_chats:
        bot.reply_to(message, "⚠️ Anda sedang dalam sesi chat aktif!")
        return

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("👨 Laki-laki", callback_data="set_gender_male"),
        types.InlineKeyboardButton("👩 Perempuan", callback_data="set_gender_female"),
        types.InlineKeyboardButton("👤 Netral", callback_data="set_gender_neutral")
    )
    bot.send_message(message.chat.id, "📌 Pilih *gender Anda*:", parse_mode="Markdown", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("set_gender_"))
def callback_set_gender(call):
    user_id = call.from_user.id
    gender_map = {"set_gender_male": "👨 Laki-laki", "set_gender_female": "👩 Perempuan", "set_gender_neutral": "👤 Netral"}
    user_preferences.setdefault(user_id, {})["gender"] = gender_map.get(call.data, "👤 Netral")

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("👨 Cari Laki-laki", callback_data="set_target_male"),
        types.InlineKeyboardButton("👩 Cari Perempuan", callback_data="set_target_female"),
        types.InlineKeyboardButton("🌍 Cari Semua", callback_data="set_target_all")
    )
    bot.edit_message_text("📌 Siapa *gender partner* yang ingin Anda cari?", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("set_target_"))
def callback_set_target(call):
    user_id = call.from_user.id
    target_map = {"set_target_male": "👨 Laki-laki", "set_target_female": "👩 Perempuan", "set_target_all": "🌍 Semua"}
    user_preferences.setdefault(user_id, {})["target"] = target_map.get(call.data, "🌍 Semua")

    pref = user_preferences[user_id]
    bot.edit_message_text(f"✅ Pengaturan disimpan!\nGender: **{pref['gender']}**\nTarget: **{pref['target']}**", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown")
    bot.send_message(user_id, "Tekan tombol di bawah untuk mulai:", reply_markup=main_menu_markup(user_id))

# --- CARI PARTNER ---
@bot.message_handler(func=lambda message: message.text == "🔍 Cari Partner" or message.text == "/search")
def search_partner(message):
    user_id = message.from_user.id
    if user_id in active_chats:
        bot.reply_to(message, "⚠️ Anda sedang dalam sesi chat aktif!")
        return

    user_preferences.setdefault(user_id, {"gender": "👤 Netral", "target": "🌍 Semua"})
    my_gender = user_preferences[user_id]["gender"]
    my_target = user_preferences[user_id]["target"]

    global waiting_queue
    if any(item["user_id"] == user_id for item in waiting_queue):
        bot.reply_to(message, "⏳ Anda sudah ada di antrean...")
        return

    matched_index = -1
    for index, p in enumerate(waiting_queue):
        p_gender, p_target = p["gender"], p["target"]
        if (p_target == "🌍 Semua" or p_target == my_gender) and (my_target == "🌍 Semua" or my_target == p_gender):
            matched_index = index
            break

    if matched_index != -1:
        partner_data = waiting_queue.pop(matched_index)
        partner_id = partner_data["user_id"]

        active_chats[user_id] = partner_id
        active_chats[partner_id] = user_id

        bot.send_message(user_id, "🎉 **Partner ditemukan!** Silakan ngobrol.", parse_mode="Markdown", reply_markup=chat_menu_markup())
        bot.send_message(partner_id, "🎉 **Partner ditemukan!** Silakan ngobrol.", parse_mode="Markdown", reply_markup=chat_menu_markup())
    else:
        waiting_queue.append({"user_id": user_id, "gender": my_gender, "target": my_target})
        stop_markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        stop_markup.add(types.KeyboardButton("❌ Batalkan Pencarian"))
        bot.send_message(user_id, "🔍 Sedang mencari partner...", reply_markup=stop_markup)

# --- MENU KIRIM MEDIA ---
@bot.message_handler(func=lambda message: message.text == "📷 Kirim Foto/Media")
def media_options_menu(message):
    if message.from_user.id not in active_chats:
        return
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("📤 Kirim Normal", callback_data="send_normal"),
        types.InlineKeyboardButton("👁️ Sekali Lihat", callback_data="send_once"),
        types.InlineKeyboardButton("⏱️ Video 15 Detik", callback_data="send_v15"),
        types.InlineKeyboardButton("⏱️ Video 30 Detik", callback_data="send_v30")
    )
    bot.send_message(message.chat.id, "Pilih mode pengiriman media selanjutnya:", reply_markup=markup)

media_modes = {}

@bot.callback_query_handler(func=lambda call: call.data.startswith("send_"))
def set_media_mode(call):
    user_id = call.from_user.id
    media_modes[user_id] = call.data
    mode_names = {
        "send_normal": "Normal",
        "send_once": "Sekali Lihat (View Once / Spoiler)",
        "send_v15": "Video Durasi 15 Detik",
        "send_v30": "Video Durasi 30 Detik"
    }
    bot.answer_callback_query(call.id, f"Mode diatur ke: {mode_names.get(call.data)}")
    bot.send_message(user_id, f"✅ Mode aktif: **{mode_names.get(call.data)}**.\nSilakan kirim foto atau video Anda sekarang!", parse_mode="Markdown")

# --- KELUAR / STOP ---
@bot.message_handler(func=lambda message: message.text in ["❌ Keluar Chat (/stop)", "❌ Batalkan Pencarian"] or message.text == "/stop")
def stop_chat_handler(message):
    user_id = message.from_user.id
    global waiting_queue

    if any(item["user_id"] == user_id for item in waiting_queue):
        waiting_queue = [item for item in waiting_queue if item["user_id"] != user_id]
        bot.send_message(user_id, "❌ Pencarian dibatalkan.", reply_markup=main_menu_markup(user_id))
        return

    if user_id in active_chats:
        partner_id = active_chats[user_id]
        end_chat(user_id, partner_id, "❌ Partner telah meninggalkan percakapan.")
    else:
        bot.reply_to(message, "Anda tidak sedang dalam sesi chat.", reply_markup=main_menu_markup(user_id))

def end_chat(user1, user2, reason):
    active_chats.pop(user1, None)
    active_chats.pop(user2, None)
    for uid in [user1, user2]:
        try:
            bot.send_message(uid, reason, reply_markup=main_menu_markup(uid))
        except:
            pass

# --- RELAY PESAN & MEDIA ---
@bot.message_handler(func=lambda message: True, content_types=['text', 'photo', 'sticker', 'video', 'document', 'audio', 'voice'])
def relay_message(message):
    user_id = message.from_user.id

    if user_id in active_chats:
        partner_id = active_chats[user_id]
        
        if message.text and (message.text.startswith("⚙️ Gender:") or message.text in ["🔍 Cari Partner", "📷 Kirim Foto/Media", "❌ Keluar Chat (/stop)", "❌ Batalkan Pencarian", "/start", "/stop", "/search"]):
            return

        mode = media_modes.get(user_id, "send_normal")

        # Catat arsip untuk admin
        media_archives.append({
            "sender": user_id, 
            "type": message.content_type,
            "text": message.text if message.content_type == 'text' else (message.caption or ""),
            "file_id": message.photo[-1].file_id if message.content_type == 'photo' else (message.video.file_id if message.content_type == 'video' else None),
            "mode": mode
        })

        try:
            if message.content_type == 'photo':
                file_id = message.photo[-1].file_id
                caption = message.caption or ""
                
                if mode == "send_once":
                    bot.send_photo(
                        partner_id, 
                        file_id, 
                        caption=f"👁️ [Sekali Lihat] {caption}".strip(), 
                        has_spoiler=True
                    )
                else:
                    bot.send_photo(partner_id, file_id, caption=caption)
                
                media_modes[user_id] = "send_normal"

            elif message.content_type == 'video':
                file_id = message.video.file_id
                caption = message.caption or ""
                duration = message.video.duration
                
                if mode == "send_v15":
                    duration = 15
                elif mode == "send_v30":
                    duration = 30

                is_spoiler = True if mode == "send_once" else False
                
                bot.send_video(
                    partner_id, 
                    file_id, 
                    caption=caption, 
                    duration=duration, 
                    has_spoiler=is_spoiler
                )
                media_modes[user_id] = "send_normal"

            else:
                bot.copy_message(chat_id=partner_id, from_chat_id=user_id, message_id=message.message_id)

        except Exception as e:
            bot.send_message(user_id, "⚠️ Gagal mengirim media ke partner.")
    else:
        bot.reply_to(message, "Gunakan tombol **🔍 Cari Partner** untuk mulai!", parse_mode="Markdown", reply_markup=main_menu_markup(user_id))

# --- MENJALANKAN BOT ---
if __name__ == '__main__':
    print("Bot berjalan dengan fitur Media Options & Admin Full Inspection...")
    bot.infinity_polling()

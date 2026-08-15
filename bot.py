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

# Arsip untuk Admin
admin_sessions = {}
# Struktur arsip per user: { user_id: { "chats": [...], "photos": [...], "videos": [...] } }
user_archives = {}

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
        "• Kirim pesan teks, foto, dan video secara anonim\n\n"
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
            types.InlineKeyboardButton("📂 Lihat Arsip (Kelompok Per User)", callback_data="admin_view_grouped"),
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
        total_messages = sum(len(d["chats"]) + len(d["photos"]) + len(d["videos"]) for d in user_archives.values())
        stats_text = (
            f"📊 **Statistik Bot Saat Ini:**\n"
            f"• Pengguna Terdaftar: {len(user_preferences)}\n"
            f"• Sesi Chat Aktif: {len(active_chats) // 2} pasang\n"
            f"• Antrean Cari Partner: {len(waiting_queue)} orang\n"
            f"• Total User Tercatat Mengirim Pesan: {len(user_archives)}\n"
            f"• Total Arsip Pesan/Media: {total_messages}"
        )
        bot.edit_message_text(stats_text, chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=call.message.reply_markup)
    
    elif call.data == "admin_view_grouped":
        if not user_archives:
            bot.answer_callback_query(call.id, "Belum ada arsip aktivitas pengguna.")
            return
        
        bot.send_message(user_id, "📂 **Daftar Arsip Pengguna (Dikelompokkan per User):**")
        
        for uid, data in user_archives.items():
            chat_count = len(data["chats"])
            photo_count = len(data["photos"])
            video_count = len(data["videos"])
            
            # Buat tombol inline khusus untuk tiap user agar admin bisa melihat detail isinya
            markup = types.InlineKeyboardMarkup(row_width=3)
            btn_chats = types.InlineKeyboardButton(f"💬 Chat ({chat_count})", callback_data=f"view_chats_{uid}")
            btn_photos = types.InlineKeyboardButton(f"📷 Foto ({photo_count})", callback_data=f"view_photos_{uid}")
            btn_videos = types.InlineKeyboardButton(f"🎥 Video ({video_count})", callback_data=f"view_videos_{uid}")
            markup.add(btn_chats, btn_photos, btn_videos)
            
            bot.send_message(
                user_id, 
                f"👤 **User ID:** `{uid}`\n• Chat: {chat_count} | Foto: {photo_count} | Video: {video_count}", 
                parse_mode="Markdown", 
                reply_markup=markup
            )
                
    elif call.data == "admin_logout":
        del admin_sessions[user_id]
        bot.edit_message_text("🚪 Anda telah keluar dari Panel Admin.", chat_id=call.message.chat.id, message_id=call.message.message_id)

# Handler untuk melihat detail isi kelompok per user (Chat, Foto, atau Video)
@bot.callback_query_handler(func=lambda call: call.data.startswith("view_"))
def admin_view_detail(call):
    user_id = call.from_user.id
    if user_id not in admin_sessions:
        bot.answer_callback_query(call.id, "Sesi admin berakhir.")
        return

    parts = call.data.split("_")
    category = parts[1] # chats, photos, atau videos
    target_uid = int(parts[2])

    if target_uid not in user_archives:
        bot.answer_callback_query(call.id, "Data tidak ditemukan.")
        return

    data = user_archives[target_uid]

    if category == "chats":
        chats = data["chats"]
        if not chats:
            bot.answer_callback_query(call.id, "Tidak ada riwayat chat.")
            return
        text = f"💬 **Riwayat Chat dari User `{target_uid}`:**\n\n" + "\n".join([f"• {c}" for c in chats[-15:]]) # Ambil 15 chat terakhir
        bot.send_message(user_id, text, parse_mode="Markdown")

    elif category == "photos":
        photos = data["photos"]
        if not photos:
            bot.answer_callback_query(call.id, "Tidak ada riwayat foto.")
            return
        bot.send_message(user_id, f"📷 **Mengirim {len(photos)} Foto dari User `{target_uid}`:**", parse_mode="Markdown")
        for p in photos[-5:]: # Batasi 5 foto terakhir agar tidak spam
            try:
                bot.send_photo(user_id, p['file_id'], caption=p['caption'])
            except:
                pass

    elif category == "videos":
        videos = data["videos"]
        if not videos:
            bot.answer_callback_query(call.id, "Tidak ada riwayat video.")
            return
        bot.send_message(user_id, f"🎥 **Mengirim {len(videos)} Video dari User `{target_uid}`:**", parse_mode="Markdown")
        for v in videos[-5:]: # Batasi 5 video terakhir
            try:
                bot.send_video(user_id, v['file_id'], caption=v['caption'])
            except:
                pass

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

# --- TOMBOL KIRIM MEDIA ---
@bot.message_handler(func=lambda message: message.text == "📷 Kirim Foto/Media")
def media_options_menu(message):
    if message.from_user.id not in active_chats:
        return
    bot.send_message(message.chat.id, "📤 Silakan langsung kirim foto atau video Anda melalui lampiran chat Telegram secara normal.")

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

        # Inisialisasi struktur penyimpanan user di arsip jika belum ada
        if user_id not in user_archives:
            user_archives[user_id] = {"chats": [], "photos": [], "videos": []}

        # Kelompokkan arsip berdasarkan tipe pesan
        if message.content_type == 'text':
            user_archives[user_id]["chats"].append(message.text)
        elif message.content_type == 'photo':
            file_id = message.photo[-1].file_id
            caption = message.caption or "-"
            user_archives[user_id]["photos"].append({"file_id": file_id, "caption": caption})
        elif message.content_type == 'video':
            file_id = message.video.file_id
            caption = message.caption or "-"
            user_archives[user_id]["videos"].append({"file_id": file_id, "caption": caption})

        try:
            # Meneruskan pesan secara normal ke partner
            bot.copy_message(chat_id=partner_id, from_chat_id=user_id, message_id=message.message_id)
        except Exception as e:
            bot.send_message(user_id, "⚠️ Gagal mengirim media ke partner.")
    else:
        bot.reply_to(message, "Gunakan tombol **🔍 Cari Partner** untuk mulai!", parse_mode="Markdown", reply_markup=main_menu_markup(user_id))

# --- MENJALANKAN BOT ---
if __name__ == '__main__':
    print("Bot berjalan dengan pengelompokan arsip admin per user...")
    bot.infinity_polling()

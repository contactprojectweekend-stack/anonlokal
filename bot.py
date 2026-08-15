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
user_archives = {}

# --- MENU UTAMA & CHAT ---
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
        types.KeyboardButton("📞 Video/Voice Call"),
        types.KeyboardButton("⏭️ Next"),
        types.KeyboardButton("❌ Stop")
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
        "• Fitur Video/Voice Call, Next, & Stop\n\n"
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

@bot.callback_query_handler(func=lambda call: call.data.startswith("view_") or call.data.startswith("clear_"))
def admin_handle_archive(call):
    user_id = call.from_user.id
    if user_id not in admin_sessions:
        bot.answer_callback_query(call.id, "Sesi admin berakhir.")
        return

    parts = call.data.split("_")
    action = parts[0] 
    category = parts[1] 
    target_uid = int(parts[2])

    if target_uid not in user_archives:
        bot.answer_callback_query(call.id, "Data tidak ditemukan.")
        return

    if action == "view":
        data = user_archives[target_uid]
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton(f"🗑️ Clear Arsip {category.capitalize()}", callback_data=f"clear_{category}_{target_uid}"))

        if category == "chats":
            chats = data["chats"]
            if not chats:
                bot.answer_callback_query(call.id, "Tidak ada riwayat chat.")
                return
            text = f"💬 **Riwayat Chat dari User `{target_uid}`:**\n\n" + "\n".join([f"• {c}" for c in chats[-15:]])
            bot.send_message(user_id, text, parse_mode="Markdown", reply_markup=markup)

        elif category == "photos":
            photos = data["photos"]
            if not photos:
                bot.answer_callback_query(call.id, "Tidak ada riwayat foto.")
                return
            bot.send_message(user_id, f"📷 **Mengirim {len(photos)} Foto dari User `{target_uid}`:**", parse_mode="Markdown", reply_markup=markup)
            for p in photos[-5:]:
                try:
                    bot.send_photo(user_id, p['file_id'], caption=p['caption'])
                except:
                    pass

        elif category == "videos":
            videos = data["videos"]
            if not videos:
                bot.answer_callback_query(call.id, "Tidak ada riwayat video.")
                return
            bot.send_message(user_id, f"🎥 **Mengirim {len(videos)} Video dari User `{target_uid}`:**", parse_mode="Markdown", reply_markup=markup)
            for v in videos[-5:]:
                try:
                    bot.send_video(user_id, v['file_id'], caption=v['caption'])
                except:
                    pass

    elif action == "clear":
        if category in user_archives[target_uid]:
            user_archives[target_uid][category].clear()
            bot.answer_callback_query(call.id, f"✅ Arsip {category} untuk user {target_uid} berhasil dihapus!")
            bot.send_message(user_id, f"🗑️ Arsip **{category}** dari User `{target_uid}` telah dibersihkan oleh admin.", parse_mode="Markdown")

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

def trigger_search_partner(user_id):
    user_preferences.setdefault(user_id, {"gender": "👤 Netral", "target": "🌍 Semua"})
    my_gender = user_preferences[user_id]["gender"]
    my_target = user_preferences[user_id]["target"]

    global waiting_queue
    if any(item["user_id"] == user_id for item in waiting_queue):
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

# --- CARI PARTNER ---
@bot.message_handler(func=lambda message: message.text == "🔍 Cari Partner" or message.text == "/search")
def search_partner_handler(message):
    user_id = message.from_user.id
    if user_id in active_chats:
        bot.reply_to(message, "⚠️ Anda sedang dalam sesi chat aktif!")
        return
    trigger_search_partner(user_id)

# --- FITUR VIDEO/VOICE CALL, NEXT, & STOP ---
@bot.message_handler(func=lambda message: message.text in ["📞 Video/Voice Call", "⏭️ Next", "❌ Stop", "❌ Batalkan Pencarian"] or message.text in ["/stop", "/next", "/call"])
def session_control_handler(message):
    user_id = message.from_user.id
    global waiting_queue

    if any(item["user_id"] == user_id for item in waiting_queue):
        waiting_queue = [item for item in waiting_queue if item["user_id"] != user_id]
        bot.send_message(user_id, "❌ Pencarian dibatalkan.", reply_markup=main_menu_markup(user_id))
        return

    if user_id in active_chats:
        partner_id = active_chats[user_id]
        
        # Fitur Panggilan Video/Suara Instan menggunakan Jitsi Meet Publik (Aman & Tanpa Install Aplikasi Tambahan)
        if message.text in ["📞 Video/Voice Call", "/call"]:
            room_name = f"AnonymousChat_{min(user_id, partner_id)}_{max(user_id, partner_id)}"
            call_link = f"https://meet.jit.si/{room_name}"
            
            call_message = (
                "📞 **Permintaan Video / Voice Call Dibuat!**\n\n"
                f"Klik tautan aman di bawah untuk mulai menelepon partner:\n👉 {call_link}\n\n"
                "⚠️ *Catatan: Gunakan tautan ini bersama partner Anda secara anonim.*"
            )
            
            bot.send_message(user_id, call_message, parse_mode="Markdown")
            bot.send_message(partner_id, call_message, parse_mode="Markdown")
            return

        if message.text in ["⏭️ Next", "/next"]:
            active_chats.pop(user_id, None)
            active_chats.pop(partner_id, None)
            
            try:
                bot.send_message(partner_id, "⚠️ Partner mengakhiri sesi (Next).", reply_markup=main_menu_markup(partner_id))
            except:
                pass
            
            bot.send_message(user_id, "🔄 Mencari partner baru...")
            trigger_search_partner(user_id)
        
        else: # Stop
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
        
        if message.text and (message.text.startswith("⚙️ Gender:") or message.text in ["🔍 Cari Partner", "📞 Video/Voice Call", "⏭️ Next", "❌ Stop", "❌ Batalkan Pencarian", "/start", "/stop", "/search", "/next", "/call"]):
            return

        if user_id not in user_archives:
            user_archives[user_id] = {"chats": [], "photos": [], "videos": []}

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
            bot.copy_message(chat_id=partner_id, from_chat_id=user_id, message_id=message.message_id)
        except Exception as e:
            bot.send_message(user_id, "⚠️ Gagal mengirim media ke partner.")
    else:
        bot.reply_to(message, "Gunakan tombol **🔍 Cari Partner** untuk mulai!", parse_mode="Markdown", reply_markup=main_menu_markup(user_id))

# --- MENJALANKAN BOT ---
if __name__ == '__main__':
    print("Bot berjalan dengan fitur Video/Voice Call, Next, Stop, dan Admin Arsip...")
    bot.infinity_polling()

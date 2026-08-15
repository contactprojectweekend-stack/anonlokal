import os
import time
import threading
import telebot
from telebot import types

# ================= CONFIGURATION =================
TOKEN = os.environ.get('8986282615:AAE9zWcjlamwpfx_JXfQr3kP0aETqcuQHp4')       # Diambil otomatis dari Railway Environment Variables
print(f"DEBUG TOKEN: {TOKEN}")
if not TOKEN:
    raise ValueError("TOKEN KOSONG! Railway gagal membaca variabel BOT_TOKEN.")
    
ADMIN_PASSWORD = "Indonesi4"               # Password untuk login admin
# =================================================

bot = telebot.TeleBot(TOKEN)

users_data = {}
waiting_queue = []
active_chats = {}
admin_sessions = set()
pending_photos = {}

@bot.message_handler(commands=['start'])
def cmd_start(message):
    user_id = message.from_user.id
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(types.KeyboardButton("👨 Cowok"), types.KeyboardButton("👩 Cewek"))
    bot.send_message(
        message.chat.id,
        "👋 Selamat datang di **Anonymous Chat Bot**.\nPilih jenis kelamin kamu:",
        parse_mode="Markdown",
        reply_markup=markup
    )
    users_data[user_id] = {"state": "CHOOSING_GENDER"}

@bot.message_handler(func=lambda msg: msg.text in ["👨 Cowok", "👩 Cewek"])
def set_gender(message):
    user_id = message.from_user.id
    gender = "Cowok" if "Cowok" in message.text else "Cewek"
    
    if user_id not in users_data:
        users_data[user_id] = {}
    users_data[user_id]["gender"] = gender
    users_data[user_id]["state"] = "MAIN_MENU"

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(types.KeyboardButton("🔍 Cari Partner"), types.KeyboardButton("👑 Admin Login"))
    bot.send_message(
        message.chat.id,
        f"✅ Gender tersimpan: **{gender}**.\nSilakan pilih menu di bawah:",
        parse_mode="Markdown",
        reply_markup=markup
    )

@bot.message_handler(func=lambda msg: msg.text == "🔍 Cari Partner")
def ask_target_gender(message):
    user_id = message.from_user.id
    if user_id in active_chats:
        bot.send_message(user_id, "⚠️ Kamu sedang dalam sesi chat. Ketik /stop untuk berhenti.")
        return
    
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=3)
    markup.add(types.KeyboardButton("🔎 Cari Cowok"), types.KeyboardButton("🔎 Cari Cewek"), types.KeyboardButton("🔎 Bebas / Acak"), types.KeyboardButton("❌ Batal"))
    bot.send_message(user_id, "Pilih target partner yang ingin kamu cari:", reply_markup=markup)

@bot.message_handler(func=lambda msg: msg.text in ["🔎 Cari Cowok", "🔎 Cari Cewek", "🔎 Bebas / Acak"])
def start_searching(message):
    user_id = message.from_user.id
    text = message.text
    
    target = "Bebas"
    if "Cowok" in text: target = "Cowok"
    elif "Cewek" in text: target = "Cewek"
    
    users_data[user_id]["target_gender"] = target
    
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("❌ Batalkan Pencarian"))
    
    bot.send_message(user_id, f"⏳ Sedang mencari partner (Target: **{target}**)... Mohon tunggu.", parse_mode="Markdown", reply_markup=markup)
    
    match_found = None
    for other_id in waiting_queue:
        if other_id == user_id: continue
        other_target = users_data.get(other_id, {}).get("target_gender", "Bebas")
        other_gender = users_data.get(other_id, {}).get("gender", "Bebas")
        my_gender = users_data[user_id]["gender"]
        
        if (target == "Bebas" or target == other_gender) and (other_target == "Bebas" or other_target == my_gender):
            match_found = other_id
            break
            
    if match_found:
        waiting_queue.remove(match_found)
        active_chats[user_id] = match_found
        active_chats[match_found] = user_id
        
        chat_menu = types.ReplyKeyboardMarkup(resize_keyboard=True)
        chat_menu.add(types.KeyboardButton("❌ Stop Chat"))
        
        bot.send_message(user_id, "🎉 **Partner ditemukan!** Silakan mulai mengobrol.", parse_mode="Markdown", reply_markup=chat_menu)
        bot.send_message(match_found, "🎉 **Partner ditemukan!** Silakan mulai mengobrol.", parse_mode="Markdown", reply_markup=chat_menu)
    else:
        if user_id not in waiting_queue:
            waiting_queue.append(user_id)

@bot.message_handler(func=lambda msg: msg.text in ["❌ Batal", "❌ Batalkan Pencarian", "❌ Stop Chat"])
def stop_or_cancel(message):
    user_id = message.from_user.id
    if user_id in waiting_queue:
        waiting_queue.remove(user_id)
        bot.send_message(user_id, "❌ Pencarian dibatalkan.")
    elif user_id in active_chats:
        partner_id = active_chats[user_id]
        del active_chats[user_id]
        del active_chats[partner_id]
        
        menu = types.ReplyKeyboardMarkup(resize_keyboard=True)
        menu.add(types.KeyboardButton("🔍 Cari Partner"), types.KeyboardButton("👑 Admin Login"))
        
        bot.send_message(user_id, "❌ Sesi chat diakhiri.", reply_markup=menu)
        bot.send_message(partner_id, "⚠️ Partner telah meninggalkan chat.", reply_markup=menu)
    
    cmd_start(message)

@bot.message_handler(func=lambda msg: msg.text == "👑 Admin Login")
def admin_login_prompt(message):
    bot.send_message(message.chat.id, "🔐 Masukkan password admin dengan format:\n`/admin <password>`", parse_mode="Markdown")

@bot.message_handler(commands=['admin'])
def admin_auth(message):
    parts = message.text.split(maxsplit=1)
    if len(parts) > 1 and parts[1] == ADMIN_PASSWORD:
        admin_sessions.add(message.from_user.id)
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add(types.KeyboardButton("📊 Status Server"), types.KeyboardButton("🚪 Logout Admin"))
        bot.send_message(message.chat.id, "👑 **Login Admin Berhasil!** Anda sekarang memonitor semua aktivitas chat & file.", parse_mode="Markdown", reply_markup=markup)
    else:
        bot.send_message(message.chat.id, "❌ Password salah!")

@bot.message_handler(func=lambda msg: msg.text == "🚪 Logout Admin")
def admin_logout(message):
    if message.from_user.id in admin_sessions:
        admin_sessions.remove(message.from_user.id)
        cmd_start(message)

@bot.message_handler(func=lambda msg: msg.text == "📊 Status Server" and msg.from_user.id in admin_sessions)
def admin_status(message):
    text = (
        f"📊 **Statistik Bot Real-Time:**\n"
        f"• Total User Terdaftar: {len(users_data)}\n"
        f"• User dalam Antrean: {len(waiting_queue)}\n"
        f"• Sesi Chat Aktif: {len(active_chats) // 2}\n"
        f"• Admin Aktif memonitor: {len(admin_sessions)}"
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

@bot.message_handler(content_types=['photo'])
def handle_photo_upload(message):
    user_id = message.from_user.id
    if user_id not in active_chats:
        bot.send_message(user_id, "⚠️ Kamu harus terhubung dengan partner untuk mengirim foto.")
        return
    
    photo_id = message.photo[-1].file_id
    pending_photos[user_id] = photo_id
    
    markup = types.InlineKeyboardMarkup()
    markup.row(
        types.InlineKeyboardButton("Normal", callback_data="photo_normal"),
        types.InlineKeyboardButton("Sekali Lihat", callback_data="photo_viewonce")
    )
    markup.row(
        types.InlineKeyboardButton("15 Detik", callback_data="photo_15"),
        types.InlineKeyboardButton("30 Detik", callback_data="photo_30")
    )
    bot.send_message(user_id, "📷 Pilih mode pengiriman foto:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("photo_"))
def process_photo_option(call):
    user_id = call.from_user.id
    if user_id not in active_chats or user_id not in pending_photos:
        bot.answer_callback_query(call.id, "Sesi foto kedaluwarsa.")
        return
    
    partner_id = active_chats[user_id]
    photo_id = pending_photos.pop(user_id)
    action = call.data.split("_")[1]
    
    bot.delete_message(call.message.chat.id, call.message.message_id)
    
    sent_msg = None
    if action == "normal":
        sent_msg = bot.send_photo(partner_id, photo_id, caption="📷 Foto (Normal)")
    elif action == "viewonce":
        sent_msg = bot.send_photo(partner_id, photo_id, caption="🔥 Foto Sekali Lihat (Akan kedaluwarsa)")
        def delete_view_once():
            time.sleep(6)
            try: bot.delete_message(partner_id, sent_msg.message_id)
            except: pass
        threading.Thread(target=delete_view_once).start()
    elif action in ["15", "30"]:
        seconds = int(action)
        sent_msg = bot.send_photo(partner_id, photo_id, caption=f"⏱️ Foto Timer ({seconds} Detik)")
        def delete_timer():
            time.sleep(seconds)
            try: bot.delete_message(partner_id, sent_msg.message_id)
            except: pass
        threading.Thread(target=delete_timer).start()

    bot.send_message(user_id, f"✅ Foto terkirim (Mode: {action.upper()}).")
    
    for admin_id in admin_sessions:
        try:
            bot.send_message(admin_id, f"🚨 **[MONITOR ADMIN]** User `{user_id}` mengirim foto ke partner `{partner_id}` (Mode: {action})", parse_mode="Markdown")
            bot.send_photo(admin_id, photo_id)
        except: pass

@bot.message_handler(func=lambda msg: True, content_types=['text', 'sticker', 'video', 'voice', 'document'])
def forward_chat_content(message):
    user_id = message.from_user.id
    
    if user_id in users_data and users_data[user_id].get("state") == "CHOOSING_GENDER":
        return
    if message.text in ["🔍 Cari Partner", "👑 Admin Login", "📊 Status Server", "🚪 Logout Admin"]:
        return

    if user_id in active_chats:
        partner_id = active_chats[user_id]
        bot.copy_message(chat_id=partner_id, from_chat_id=user_id, message_id=message.message_id)
        
        for admin_id in admin_sessions:
            try:
                bot.send_message(admin_id, f"📝 **[MONITOR]** `{user_id}` ➡️ `{partner_id}`:", parse_mode="Markdown")
                bot.copy_message(chat_id=admin_id, from_chat_id=user_id, message_id=message.message_id)
            except: pass
    else:
        bot.send_message(user_id, "⚠️ Ketik /start atau klik '🔍 Cari Partner' untuk mulai.")

print("Bot Berjalan...")
bot.infinity_polling()

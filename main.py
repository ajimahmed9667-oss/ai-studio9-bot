import telebot
import google.generativeai as genai
import requests
import time
import sqlite3
from telebot import types

# --- কনফিগারেশন (আপনার দেওয়া সব তথ্য এখানে সেট করা) ---
BOT_TOKEN = "8900521053:AAG2kceOMsTwDNfG3bRd4zebkjE0hnJ952Y"
GEMINI_API_KEY = "AQ.Ab8RN6Imodtitzn6ZS17_HwQ4g9Rh2EAlBO6aR03jLgaV0zEaA"
ADMIN_ID = 8256036404  # আপনার টেলিগ্রাম আইডি

# আপনার আসল ইনকাম লিংক এবং বিজ্ঞাপনের টেক্সট
AD_LINK = "https://shrinkme.click/uhj36VJ"  
AD_TEXT = f"🎁 **আজকের স্পেশাল অফার ও ফ্রিতে ডায়মন্ড কোড জিততে নিচের লিংকে ক্লিক করুন!**\n\n🔗 [এখানে ক্লিক করুন]({AD_LINK})"

# এআই সেটআপ
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-pro')
bot = telebot.TeleBot(BOT_TOKEN)

# ডেটাবেজ সেটআপ (ইউজার আইডি সেভ রাখার জন্য)
conn = sqlite3.connect('users.db', check_same_thread=False)
cursor = conn.cursor()
cursor.execute('''CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY)''')
conn.commit()

# ইউজারের লাস্ট অ্যাড দেখানোর সময় ট্র্যাক করার জন্য ডিকশনারি
user_last_ad_time = {}

# ডেটাবেজে ইউজার সেভ করার ফাংশন
def save_user(user_id):
    try:
        cursor.execute("INSERT OR IGNORE INTO users (id) VALUES (?)", (user_id,))
        conn.commit()
    except Exception as e:
        print(e)

# ২ মিনিট পর পর অ্যাড দেখানোর লজিক চেক করার ফাংশন
def check_and_send_ad(message):
    user_id = message.chat.id
    current_time = time.time()
    
    # যদি শেষ অ্যাড দেখার পর ১২০ সেকেন্ড (২ মিনিট) পার হয়
    if user_id not in user_last_ad_time or (current_time - user_last_ad_time[user_id]) >= 120:
        bot.send_message(user_id, AD_TEXT, parse_mode="Markdown", disable_web_page_preview=True)
        user_last_ad_time[user_id] = current_time

# --- বট কমান্ডস ---

# /start কমান্ড
@bot.message_handler(commands=['start'])
def send_welcome(message):
    save_user(message.chat.id)
    welcome_text = "🔥 **AI STUDIO 20260 বটে আপনাকে स्वागतম!** 🔥\n\nএখানে আপনি আমার সাথে মন খুলে বাংলায় আড্ডা দিতে পারবেন এবং যেকোনো লোগো বা ছবি বানাতে পারবেন।\n\n🎨 **ছবি বানাতে লিখুন:** `বানাও` লিখে আপনার ছবির বর্ণনা দিন (যেমন: *বানাও একটি গেমিং লোগো*)\n💬 **আড্ডা দিতে:** যেকোনো সাধারণ মেসেজ লিখুন।"
    bot.reply_to(message, welcome_text, parse_mode="Markdown")

# /admin প্যানেল কমান্ড (শুধু আপনার জন্য)
@bot.message_handler(commands=['admin'])
def admin_panel(message):
    if message.chat.id == ADMIN_ID:
        cursor.execute("SELECT COUNT(*) FROM users")
        total_users = cursor.fetchone()[0]
        
        markup = types.InlineKeyboardMarkup()
        btn_broadcast = types.InlineKeyboardButton("📢 সবাইকে মেসেজ পাঠান (Broadcast)", callback_data="broadcast")
        markup.add(btn_broadcast)
        
        bot.send_message(ADMIN_ID, f"🖥️ **অ্যাডমিন প্যানেল**\n\n👥 মোট ইউজার: {total_users} জন", reply_markup=markup, parse_mode="Markdown")
    else:
        bot.reply_to(message, "❌ আপনি এই বটের অ্যাডমিন নন।")

# ব্রডকাস্ট মেসেজ হ্যান্ডলার
@bot.callback_query_handler(func=lambda call: call.data == "broadcast")
def start_broadcast(call):
    if call.message.chat.id == ADMIN_ID:
        msg = bot.send_message(ADMIN_ID, "📝 আপনি যে মেসেজটি সবাইকে পাঠাতে চান, তা এখন এখানে লিখে পাঠান:")
        bot.register_next_step_handler(msg, send_broadcast_messages)

def send_broadcast_messages(message):
    if message.chat.id == ADMIN_ID:
        text_to_send = message.text
        cursor.execute("SELECT id FROM users")
        all_users = cursor.fetchall()
        
        success = 0
        for user in all_users:
            try:
                bot.send_message(user[0], text_to_send)
                success += 1
                time.sleep(0.05)
            except:
                pass
        bot.send_message(ADMIN_ID, f"📢 ব্রডকাস্ট সফল! {success} জন ইউজারের কাছে মেসেজ পাঠানো হয়েছে।")

# --- মূল চ্যাট এবং ছবি তৈরির হ্যান্ডলার ---
@bot.message_handler(func=lambda message: True)
def handle_all_messages(message):
    save_user(message.chat.id)
    user_text = message.text.lower()
    
    # প্রথমে চেক করবে অ্যাড দেখানোর সময় হয়েছে কি না
    check_and_send_ad(message)
    
    # ১. ছবি বা লোগো বানানোর রিকোয়েস্ট ফিল্টার
    if "বানাও" in user_text or "make" in user_text or "create" in user_text or "image" in user_text:
        prompt = message.text.replace("বানাও", "").replace("make", "").replace("create", "").replace("image", "").strip()
        if not prompt:
            bot.reply_to(message, "❌ দয়া করে 'বানাও' লেখার পর আপনি কেমন ছবি চান তা বিস্তারিত লিখুন।")
            return
            
        bot.reply_to(message, "⏳ আপনার চমৎকার ছবিটি তৈরি করা হচ্ছে, দয়া করে একটু অপেক্ষা করুন...")
        
        try:
            # Free Pollinations AI ব্যবহার করে ছবি জেনারেট এবং বুস্ট
            enhanced_prompt = f"{prompt}, 3D gaming mascot style, neon glowing lighting, highly detailed esports vector logo"
            img_url = f"https://image.pollinations.ai/prompt/{requests.utils.quote(enhanced_prompt)}?width=1080&height=1080&enhanced=true"
            
            # ডাউনলোড করার জন্য শর্টলিংক বাটন সহ ছবি পাঠানো
            markup = types.InlineKeyboardMarkup()
            btn_download = types.InlineKeyboardButton("📥 Download HD Quality", url=AD_LINK)
            markup.add(btn_download)
            
            bot.send_photo(message.chat.id, img_url, caption=f"✨ আপনার বর্ণনানুযায়ী তৈরি ছবি:\n\n`{prompt}`", reply_markup=markup, parse_mode="Markdown")
        except Exception as e:
            bot.reply_to(message, "❌ দুঃখিত, এই মুহূর্তে ছবি তৈরি করা যায়নি। আবার চেষ্টা করুন।")
            
    # ২. সাধারণ এআই আড্ডা (Gemini AI)
    else:
        try:
            response = model.generate_content(message.text + " (সবসময় মিষ্টি বাংলায় খুব সংক্ষেপে উত্তর দাও বন্ধু হিসেবে)")
            bot.reply_to(message, response.text)
        except Exception as e:
            bot.reply_to(message, "🤖 আমি আপনার কথাটি বুঝতে পেরেছি, কিন্তু আমার সার্ভার একটু ব্যস্ত। আবার বলুন তো?")

# বট চালু করা
print("बट সফলভাবে চালু হয়েছে...")
bot.infinity_polling()
          

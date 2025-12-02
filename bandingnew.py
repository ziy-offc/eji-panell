import os
import time
import json
import random
import threading
import smtplib
import imaplib
import email
import sys
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from dotenv import load_dotenv

# Coba import telebot, jika belum ada kasih info
try:
    from telebot import TeleBot, types
except ImportError:
    os.system("pip install pyTelegramBotAPI python-dotenv")
    from telebot import TeleBot, types

# ---------------- WARNA & CONSOLE ----------------
# Kode warna ANSI untuk tampilan console keren
R = "\033[91m"  # Red
G = "\033[92m"  # Green
Y = "\033[93m"  # Yellow
B = "\033[94m"  # Blue
C = "\033[96m"  # Cyan
W = "\033[97m"  # White
RESET = "\033[0m"

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def banner():
    clear_screen()
    print(f"""{C}
    ██████╗  █████╗ ██████╗  █████╗ 
    ██╔══██╗██╔══██╗██╔══██╗██╔══██╗
    ██████╔╝███████║██████╔╝███████║
    ██╔══██╗██╔══██║██╔══██╗██╔══██║
    ██║  ██║██║  ██║██║  ██║██║  ██║
    ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝
    {W}>> {R}BANDING ENGINE V2.0 PRO {W}<<
    {Y}Powered by @R4raaasukamatcha{RESET}
    """)

def log_print(text, type="INFO"):
    """Print dengan timestamp dan warna"""
    now = datetime.now().strftime("%H:%M:%S")
    if type == "INFO":
        print(f"{W}[{now}] {G}[INFO]{W} {text}")
    elif type == "ERROR":
        print(f"{W}[{now}] {R}[ERROR]{W} {text}")
    elif type == "WARN":
        print(f"{W}[{now}] {Y}[WARN]{W} {text}")
    elif type == "INPUT":
        print(f"{W}[{now}] {C}[INPUT]{W} {text}", end="")

# ---------------- SETUP CONF ----------------
ENV_FILE = ".env"

def setup_wizard():
    """Meminta input user jika .env belum lengkap"""
    load_dotenv()
    token = os.getenv("BOT_TOKEN")
    owner = os.getenv("OWNER")

    if not token or not owner:
        banner()
        print(f"{Y}[!] Konfigurasi belum ditemukan/lengkap.{RESET}")
        print(f"{W}Silakan masukkan data bot Anda:{RESET}\n")
        
        if not token:
            log_print("Masukkan Bot Token: ", "INPUT")
            token = input().strip()
        
        if not owner:
            log_print("Masukkan ID Owner (Angka): ", "INPUT")
            owner = input().strip()
        
        # Simpan ke .env
        with open(ENV_FILE, "a") as f:
            if not os.getenv("BOT_TOKEN"): f.write(f"\nBOT_TOKEN={token}")
            if not os.getenv("OWNER"): f.write(f"\nOWNER={owner}")
            # Template email dummy jika kosong
            if not os.getenv("EMAIL1"):
                f.write("\n# Masukkan email SMTP di bawah ini (Format: EMAIL1=xxx APP_PASSWORD1=xxx)")
                f.write("\nEMAIL1=emailmu@gmail.com")
                f.write("\nAPP_PASSWORD1=passwordapp")
        
        print(f"\n{G}[SUCCESS] Data disimpan! Restarting...{RESET}")
        time.sleep(2)
        # Reload env var
        os.environ["BOT_TOKEN"] = token
        os.environ["OWNER"] = owner

setup_wizard()
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
MAIN_OWNER_ID = os.getenv("OWNER")
SUPPORT_EMAIL = "android@support.whatsapp.com"

# Load Accounts
ACCOUNTS = []
for i in range(1, 11):
    e = os.getenv(f"EMAIL{i}")
    p = os.getenv(f"APP_PASSWORD{i}")
    if e and p and "emailmu" not in e: # filter dummy
        ACCOUNTS.append({"email": e, "pass": p})

# Init Bot
bot = TeleBot(BOT_TOKEN)

# ---------------- DATA PERSISTENCE ----------------
DATA_FILE = "data_console.json"
IMAGE_URL = "https://files.catbox.moe/dyw1pr.jpeg"

DEFAULT_DATA = {
    "premium": {},
    "owners": [],
    "groups": [],
    "config": {"maintenance": False, "cooldown": 120}
}

cooldowns = {}
start_time = time.time()

def load_data():
    if os.path.exists(DATA_FILE):
        try: return json.load(open(DATA_FILE))
        except: return DEFAULT_DATA.copy()
    return DEFAULT_DATA.copy()

def save_data(d):
    with open(DATA_FILE, "w") as f: json.dump(d, f, indent=2)

data = load_data()

# ---------------- HELPERS ----------------
def get_uptime():
    return str(timedelta(seconds=int(time.time() - start_time)))

def is_owner(uid):
    uid = str(uid)
    return uid == str(MAIN_OWNER_ID) or uid in data['owners']

def get_role(uid):
    if is_owner(uid): return "OWNER"
    if str(uid) in data['premium']: return "PREMIUM"
    return "NO ROLE"

def notify_owner_log(text):
    """Kirim log ke Owner di Telegram & Print di Console"""
    log_print(text, "INFO")
    try: bot.send_message(MAIN_OWNER_ID, f"🔔 <b>LOG:</b> {text}", parse_mode="HTML")
    except: pass

# ---------------- SMTP ENGINE ----------------
def send_email_smtp(acc, nomor):
    log_print(f"Mengirim email ke {nomor} via {acc['email']}...", "WARN")
    body = (f"Helo pihak WhatsApp, perkenalkan nama saya (panns) saya ingin mengajukan banding "
            f"tentang mendaftar nomor telefon, saat registrasi muncul teks (login tidak tersedia) "
            f"mohon untuk memperbaiki masalah tersebut, nomor saya {nomor}")
    msg = MIMEText(body)
    msg["From"] = acc["email"]
    msg["To"] = SUPPORT_EMAIL
    msg["Subject"] = "Banding WhatsApp"
    
    try:
        srv = smtplib.SMTP("smtp.gmail.com", 587, timeout=20)
        srv.starttls()
        srv.login(acc["email"], acc["pass"])
        srv.sendmail(acc["email"], SUPPORT_EMAIL, msg.as_string())
        srv.quit()
        log_print(f"Email TERKIRIM ke {nomor}", "INFO")
        return True, None
    except Exception as e:
        log_print(f"Email GAGAL: {e}", "ERROR")
        return False, str(e)

def check_imap(acc, after_ts, chat_id, nomor):
    log_print(f"Memulai Watcher IMAP untuk {nomor}...", "INFO")
    end = time.time() + 180
    try:
        M = imaplib.IMAP4_SSL("imap.gmail.com")
        M.login(acc["email"], acc["pass"])
        while time.time() < end:
            M.select("INBOX")
            stat, msgs = M.search(None, 'ALL')
            if stat == "OK":
                for mid in reversed(msgs[0].split()[-3:]):
                    _, d = M.fetch(mid, "(RFC822)")
                    em = email.message_from_bytes(d[0][1])
                    if "whatsapp" in (em.get("From") or "").lower():
                        # Found!
                        log_print(f"BALASAN DITEMUKAN untuk {nomor}", "INFO")
                        text = f"🔔 <b>BALASAN DITERIMA!</b>\nNomor: {nomor}\nSubjek: {em.get('Subject')}"
                        bot.send_message(chat_id, text, parse_mode="HTML")
                        return
            time.sleep(10)
    except Exception as e:
        log_print(f"IMAP Error: {e}", "ERROR")

# ---------------- HANDLERS ----------------

@bot.message_handler(commands=['start'])
def cmd_start(m):
    log_print(f"User {m.from_user.id} mengetik /start", "INFO")
    
    # Intro
    intro = bot.reply_to(m, "⏳ <b>WELCOME TO BOT...</b>", parse_mode="HTML")
    time.sleep(1)
    try: bot.edit_message_text("⚡ <b>POWERED BY @R4raaasukamatcha</b>", m.chat.id, intro.message_id, parse_mode="HTML")
    except: pass
    time.sleep(1)
    try: bot.delete_message(m.chat.id, intro.message_id)
    except: pass

    # Menu
    capt = f"""
𝐑𝐀𝐑𝐀 𝐅𝐈𝐗 𝐑𝐄𝐀𝐃 𝐍𝐔𝐌𝐁𝐄𝐑
<blockquote>RUNTIME: {get_uptime()}</blockquote>
<blockquote>DEVELOPER: @R4raaasukamatcha</blockquote>
<blockquote>PENGGUNA: @{m.from_user.username}
ROLE: {get_role(m.from_user.id)}</blockquote>\n\n<blockquote>®ZIYOFFC</blockquote>
"""
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("BANDING", callback_data="menu_banding"),
        types.InlineKeyboardButton("OWNER MENU", callback_data="menu_owner")
    )
    bot.send_photo(m.chat.id, IMAGE_URL, caption=capt, reply_markup=kb)

@bot.callback_query_handler(func=lambda call: True)
def cb_handler(call):
    if call.data == "menu_owner":
        if not is_owner(call.from_user.id):
            return bot.answer_callback_query(call.id, "❌ KHUSUS OWNER!", show_alert=True)
        bot.edit_message_caption(
            "𝐑𝐀𝐑𝐀 𝐅𝐈𝐗 𝐑𝐄𝐀𝐃 𝐍𝐔𝐌𝐁𝐄𝐑\n\n/addgroup /addprem /delprem /listprem /addown /delown /setjeda /mintance\n\n<blockquote>®ZIYOFFC</blockquote>",
            call.message.chat.id, call.message.message_id, reply_markup=call.message.reply_markup
        )
    elif call.data == "menu_banding":
        bot.edit_message_caption(
            "𝐑𝐀𝐑𝐀 𝐅𝐈𝐗 𝐑𝐄𝐀𝐃 𝐍𝐔𝐌𝐁𝐄𝐑\n\n/banding +62xxx /me /info /status\n\n<blockquote>®ZIYOFFC</blockquote>",
            call.message.chat.id, call.message.message_id, reply_markup=call.message.reply_markup
        )

@bot.message_handler(commands=['banding'])
def cmd_banding(m):
    uid = str(m.from_user.id)
    
    # Validasi
    if data['config']['maintenance'] and not is_owner(uid):
        return bot.reply_to(m, "<blockquote>⛔MAINTANCE⛔</blockquote>\n\n<blockquote>MAINTENANCE SERVER</b>\nHubungi @R4raaasukamatchaa</blockquote>\n\n<blockquote>©ZIYOFFC</blockquote>", parse_mode="HTML")
    
    if not is_owner(uid):
        # Cek Group
        if m.chat.id not in data['groups']:
            return bot.reply_to(m, "❌ Grup belum terdaftar.")
        # Cek Cooldown
        last = cooldowns.get(uid, 0)
        jeda = data['config']['cooldown']
        if time.time() - last < jeda:
            return bot.reply_to(m, f"⏳ Tunggu {int(jeda - (time.time() - last))} detik.")

    try: nomor = m.text.split()[1]
    except: return bot.reply_to(m, "Format: /banding +62xxx")

    if not ACCOUNTS:
        return bot.reply_to(m, "❌ SMTP Kosong. Cek Console.")

    # Eksekusi
    cooldowns[uid] = time.time()
    acc = random.choice(ACCOUNTS)
    
    log_print(f"EXEC: {m.from_user.username} -> {nomor}", "WARN")
    
    msg = bot.reply_to(m, "🔄 <b>Connecting...</b>", parse_mode="HTML")
    time.sleep(1)
    bot.edit_message_text("📨 <b>Sending Email...</b>\n[████░░░░░░] 40%", m.chat.id, msg.message_id, parse_mode="HTML")
    
    ok, err = send_email_smtp(acc, nomor)
    
    if ok:
        bot.edit_message_text("✅ <b>SUCCESS!</b>\n[██████████] 100%", m.chat.id, msg.message_id, parse_mode="HTML")
        detil = f"""
✅ <b>BANDING BERHASIL DIKIRIM!</b>
📱 Nomor: {nomor}
📧 SMTP: {acc['email']}
👤 By: @{m.from_user.username}
"""
        bot.edit_message_text(detil, m.chat.id, msg.message_id, parse_mode="HTML")
        threading.Thread(target=check_imap, args=(acc, time.time(), m.chat.id, nomor)).start()
        notify_owner_log(f"Banding SUKSES: {nomor} by @{m.from_user.username}")
    else:
        err_txt = "⛔ <b>LIMIT TERCAPAI</b>" if "limit" in str(err).lower() else f"❌ Error: {err}"
        bot.edit_message_text(err_txt, m.chat.id, msg.message_id, parse_mode="HTML")

# Admin Features Simple
@bot.message_handler(commands=['addgroup'])
def f_addg(m):
    if is_owner(m.from_user.id):
        data['groups'].append(m.chat.id)
        save_data(data)
        bot.reply_to(m, "✅ Group Added")

@bot.message_handler(commands=['mintance'])
def f_maint(m):
    if is_owner(m.from_user.id):
        data['config']['maintenance'] = not data['config']['maintenance']
        save_data(data)
        st = "ON" if data['config']['maintenance'] else "OFF"
        bot.reply_to(m, f"🛠 Maintenance: {st}")

# ---------------- RUN ----------------
if __name__ == "__main__":
    banner()
    if not ACCOUNTS:
        print(f"{Y}[WARN] Tidak ada akun SMTP di .env! Fitur banding tidak akan jalan.{RESET}")
    else:
        print(f"{G}[OK] {len(ACCOUNTS)} Akun SMTP dimuat.{RESET}")
    
    print(f"{C}[SYSTEM] Bot sedang berjalan... (CTRL+C untuk stop){RESET}")
    print(f"{C}[SYSTEM] Login sebagai Owner ID: {MAIN_OWNER_ID}{RESET}\n")
    
    try:
        bot.polling(non_stop=True)
    except Exception as e:
        log_print(f"CRITICAL ERROR: {e}", "ERROR")

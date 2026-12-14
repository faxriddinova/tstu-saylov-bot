import asyncio
import json
import os
import html
import csv
import io
import uuid
from datetime import datetime, timedelta, timezone
import aiohttp
from aiohttp import web

# ==================== SOZLAMALAR ====================
TOKEN = "9092926452:AAFOv7bz94Wv5pr4yvP2upQfb5wiQejFAhE"
KANAL = "@tstu_yoshlarittifoqi"
MAJBURIY_TEKSHIRUV = False  # Kanalga admin bo'lgach True qiling

TZ = timezone(timedelta(hours=5))
DEFAULT_DEADLINE = datetime(2026, 12, 18, 23, 59, 0, tzinfo=TZ).timestamp()
URL = f"https://api.telegram.org/bot{TOKEN}"
DB_FILE = "saylov_baza_final.json"

EMOJI = {
    "BINO": "5449385502220240781",
    "PLUS1": "5256250435055920155",
    "USER": "5258011929993026890",
    "DOT": "5818665600624365278",
    "CHECK": "5460960662421257616",
    "CHART": "5411463294638655102",
    "TROPHY": "5411463294638655102",
    "WARN": "5420323339723881652",
    "ANNOUNCE": "6021418126061605425",
    "BOLT": "5460960662421257616",
    "CLOCK": "5983150113483134607",
    "LIST": "6034969813032374911",
    "BACK": "5875082500023258804",
    "GIFT": "6032644646587338669"
}

NOMZODLAR = [
    {"id": 1, "kat": "Fakultet yetakchilari", "fio": "Ergashov Farrux O‘tkirjon o‘g‘li", "info": "Elektrotexnika va kompyuter muhandisligi fakulteti", "fak": "Elektrotexnika va kompyuter muhandisligi"},
    {"id": 2, "kat": "Fakultet yetakchilari", "fio": "Abdulazizov Ulug‘bek Oybek o‘g‘li", "info": "Aviatsiya transporti muhandisligi fakulteti", "fak": "Aviatsiya transporti muhandisligi"},
    {"id": 3, "kat": "Fakultet yetakchilari", "fio": "Mastonov Muhammadyusuf Muzaffar o‘g‘li", "info": "Temir yo‘l transporti muhandisligi fakulteti", "fak": "Temir yo‘l transporti muhandisligi"},
    {"id": 4, "kat": "Fakultet yetakchilari", "fio": "Toshpo‘latov Javohir Ikromjon o‘g‘li", "info": "Transport tizimlari boshqaruvi fakulteti", "fak": "Transport tizimlari boshqaruvi"},
    {"id": 5, "kat": "Fakultet yetakchilari", "fio": "Qodirov Asadbek Abduraxmon o‘g‘li", "info": "Iqtisodiyot fakulteti", "fak": "Iqtisodiyot fakulteti"},
    {"id": 6, "kat": "Fakultet yetakchilari", "fio": "Erkinov Dilshod Dilmurod o‘g‘li", "info": "Qurilish muhandisligi fakulteti", "fak": "Qurilish muhandisligi"},
    {"id": 7, "kat": "Fakultet yetakchilari", "fio": "Abduraxmonov Abbos Ikromjon o‘g‘li", "info": "Avtomobil transporti muhandisligi fakulteti", "fak": "Avtomobil transporti muhandisligi"},
    {"id": 8, "kat": "Fakultet yetakchilari", "fio": "Numonjonov Islombek Ibrohim o‘g‘li", "info": "Avtomobil yo‘llari muhandisligi fakulteti", "fak": "Avtomobil yo‘llari muhandisligi"},
    {"id": 9, "kat": "Yo‘nalish koordinatorlari", "fio": "Najmiddinov Subhiddin Abdumo‘min o‘g‘li", "info": "Intellektual loyihalar koordinatori"},
    {"id": 10, "kat": "Yo‘nalish koordinatorlari", "fio": "Mansurov Ardasher Azamat o‘g‘li", "info": "Besh tashabbus loyihalari koordinatori"},
    {"id": 11, "kat": "Yo‘nalish koordinatorlari", "fio": "Dadamirzayev Nozim Nodirjon o‘g‘li", "info": "Harbiy-vatanparvarlik loyihalari koordinatori"},
    {"id": 12, "kat": "Yo‘nalish koordinatorlari", "fio": "Tog‘aymurodov Asqarali Abdumalik o‘g‘li", "info": "Tadbirkorlik va innovatsion loyihalar koordinatori"},
    {"id": 13, "kat": "Yo‘nalish koordinatorlari", "fio": "Norboyev Baxrom Sherzod o‘g‘li", "info": "«Yoshlar daftari» va metsenatlik dasturlari koordinatori"},
    {"id": 14, "kat": "Yo‘nalish koordinatorlari", "fio": "Sotivoldiyeva Mehribon Ilhomjon qizi", "info": "Talaba qizlar koordinatori"},
    {"id": 15, "kat": "Yo‘nalish koordinatorlari", "fio": "Raxmatov Fexro‘z Fazliddin o‘g‘li", "info": "Talabalar turar-joyi koordinatori"},
    {"id": 16, "kat": "Yo‘nalish koordinatorlari", "fio": "Amangeldiyeva Gulsevar Aybek qizi", "info": "Matbuot kotibi"},
    {"id": 17, "kat": "Yo‘nalish koordinatorlari", "fio": "Pardaboyev Azizbek Farxod o‘g‘li", "info": "Yoshlar ittifoqi yo‘nalish koordinatori"},
    {"id": 18, "kat": "Yo‘nalish koordinatorlari", "fio": "Dostonov Eldiyor Elmurod o‘g‘li", "info": "Yoshlar ittifoqi yo‘nalish koordinatori"},
    {"id": 19, "kat": "Yo‘nalish koordinatorlari", "fio": "Sabriddinov Shoxrux Sanjar o‘g‘li", "info": "Yoshlar ittifoqi yo‘nalish koordinatori"}
]

NOMZOD_BY_ID = {str(n["id"]): n for n in NOMZODLAR}
DB = {}
session = None
db_lock = asyncio.Lock()
save_pending = False


def now_uz():
    return datetime.now(TZ)


def em(key, fallback):
    return f'<tg-emoji emoji-id="{EMOJI[key]}">{fallback}</tg-emoji>'


def btn(text, callback_data=None, url=None, copy_text=None, switch_inline=None, style=None, emoji_key=None):
    b = {"text": text}
    if callback_data:
        b["callback_data"] = callback_data
    if url:
        b["url"] = url
    if copy_text:
        b["copy_text"] = {"text": copy_text}
    if switch_inline is not None:
        b["switch_inline_query"] = switch_inline
    if style:
        b["style"] = style
    if emoji_key and emoji_key in EMOJI:
        b["icon_custom_emoji_id"] = EMOJI[emoji_key]
    return b


def load_db():
    global DB
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                DB = json.load(f)
        except Exception:
            pass
    DB.setdefault("records", [])
    DB.setdefault("admin", None)
    DB.setdefault("end_ts", DEFAULT_DEADLINE)
    DB.setdefault("closed", False)
    DB.setdefault("hide_results", False)
    DB.setdefault("seen_users", [])


async def save_db_async():
    global save_pending
    async with db_lock:
        try:
            tmp = f"{DB_FILE}.tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(DB, f, ensure_ascii=False, indent=2)
            os.replace(tmp, DB_FILE)
        except Exception as e:
            print("Saqlashda xato:", e)
    save_pending = False


def schedule_save():
    global save_pending
    if not save_pending:
        save_pending = True
        asyncio.create_task(save_db_async())


def get_vote_counts():
    counts = {str(n["id"]): 0 for n in NOMZODLAR}
    for r in DB["records"]:
        if r["status"] == "active":
            nid = str(r["nomzod_id"])
            if nid in counts:
                counts[nid] += 1
    return counts


def get_user_voted_nid(user_id, kat):
    for r in DB["records"]:
        if str(r["user_id"]) == str(user_id) and r["kat"] == kat and r["status"] == "active":
            return str(r["nomzod_id"])
    return None


async def api(method, payload):
    url = f"{URL}/{method}"
    try:
        async with session.post(url, data=payload, timeout=6) as resp:
            return await resp.json()
    except Exception:
        return {"ok": False}


async def answer_cb(cb_id, text=None, show_alert=False):
    payload = {"callback_query_id": cb_id}
    if text:
        payload["text"] = text
        payload["show_alert"] = str(show_alert).lower()
    await api("answerCallbackQuery", payload)


async def check_sub(user_id):
    if not MAJBURIY_TEKSHIRUV:
        return True
    res = await api("getChatMember", {"chat_id": KANAL, "user_id": user_id})
    return res.get("result", {}).get("status", "") in ["creator", "administrator", "member"]


def get_status_line():
    if DB.get("closed"):
        return f"{em('WARN', '🔒')} <b>Saylov yakunlangan!</b>"
    rem = int(DB["end_ts"] - now_uz().timestamp())
    if rem <= 0:
        DB["closed"] = True
        schedule_save()
        return f"{em('WARN', '🔒')} <b>Saylov yakunlangan!</b>"
    days, r = divmod(rem, 86400)
    hrs, r = divmod(r, 3600)
    mins, _ = divmod(r, 60)
    left = f"{days} kun {hrs} soat {mins} daqiqa" if days > 0 else f"{hrs} soat {mins} daqiqa"
    return f"{em('CLOCK', '⏳')} Tugashiga: <b>{left}</b>"


def make_bar(pct):
    filled = max(0, min(10, round(pct / 10)))
    return "▰" * filled + "▱" * (10 - filled)


async def push_screen(chat_id, text, kb, msg_id=None):
    if len(text) > 4000:
        text = text[:3980] + "..."
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "reply_markup": json.dumps({"inline_keyboard": kb})
    }
    if msg_id:
        p_edit = dict(payload)
        p_edit["message_id"] = msg_id
        res = await api("editMessageText", p_edit)
        if res.get("ok"):
            return
    await api("sendMessage", payload)


async def main_menu(chat_id, fname, msg_id=None, is_adm=False):
    kb = [
        [btn("Fakultet yetakchilari", "cat_Fakultet yetakchilari", style="primary", emoji_key="BINO")],
        [btn("Yo‘nalish koordinatorlari", "cat_Yo‘nalish koordinatorlari", style="primary", emoji_key="USER")],
        [btn("Jonli natijalar va reyting", "results", style="success", emoji_key="CHART")],
        [btn("Tanlov haqida ma’lumot", "info_page", style="primary", emoji_key="LIST")]
    ]
    if is_adm:
        kb.append([btn("Admin boshqaruvi", "admin_panel", style="danger", emoji_key="ANNOUNCE")])
    txt = (
        f"{em('BINO', '🏛')} <b>TSTU YOSHLAR ITTIFOQI SAYLOVI</b>\n\n"
        f"Assalomu alaykum, <b>{html.escape(fname)}</b>! Xush kelibsiz!\n"
        f"<blockquote>{em('CLOCK', '📅')} Tanlov <b>18-dekabr, soat 23:59</b> ga qadar davom etadi.\n{get_status_line()}</blockquote>\n"
        f"{em('BOLT', '⚡')} Ovoz berish uchun yo‘nalishni tanlang:"
    )
    await push_screen(chat_id, txt, kb, msg_id)


async def show_info(chat_id, msg_id=None):
    txt = (
        f"{em('DOT', '🔴')} <b>TANLOV</b>\n\n"
        f"{em('TROPHY', '🏆')} <b>“ENG YAXSHI FAKULTET YETAKCHISI VA KOORDINATORI” TANLOVI</b>\n\n"
        f"{em('LIST', '📋')} Talabalar orasida faolligi, tashabbuskorligi, fidoyiligi hamda yetakchilik salohiyati bilan ajralib turgan Yoshlar ittifoqi fakultet yetakchilari va koordinatorlarini aniqlash maqsadida <b>“Eng yaxshi fakultet yetakchisi”</b> hamda <b>“Eng yaxshi koordinator”</b> tanlovlari o‘tkazilmoqda!\n\n"
        f"<blockquote>{em('CHECK', '✅')} <b>Ovoz berish tartibi:</b>\n"
        f"• Har bir talaba <b>Fakultet yetakchilari</b> yo‘nalishida 1 marta;\n"
        f"• <b>Yo‘nalish koordinatorlari</b> yo‘nalishida 1 marta munosib nomzodga ovoz berishi mumkin.\n\n"
        f"{em('CLOCK', '📅')} Tanlov <b>18-dekabr, soat 23:59</b> ga qadar davom etadi.\n"
        f"{get_status_line()}</blockquote>\n\n"
        f"{em('GIFT', '🎁')} <b>Sizni qimmatbaho sovg‘alar kutyapti!</b>"
    )
    kb = [
        [btn("Ovoz berishga o‘tish", "menu", style="success", emoji_key="CHECK")],
        [btn("Do‘stlarga ulashish", switch_inline="TSTU Yoshlar ittifoqi saylovida ishtirok eting va munosib nomzodga ovoz bering!", style="primary", emoji_key="USER")],
        [btn("Orqaga", "menu", style="danger", emoji_key="BACK")]
    ]
    await push_screen(chat_id, txt, kb, msg_id)


async def show_cand(chat_id, msg_id, kat, user_id=None):
    items = [n for n in NOMZODLAR if n["kat"] == kat]
    counts = get_vote_counts()
    hide = DB.get("hide_results", False)
    voted_nid = get_user_voted_nid(user_id, kat) if user_id is not None else None

    txt = f"{em('LIST', '📋')} <b>{html.escape(kat).upper()}</b>\n{get_status_line()}\n"
    if voted_nid:
        txt += f"\n{em('CHECK', '✅')} <b>Siz ovoz berdingiz!</b> Bu yo‘nalishda qayta ovoz berish mumkin emas.\n"
    txt += "\n"

    kb = []
    for i, n in enumerate(items):
        nid_str = str(n["id"])
        c = counts[nid_str]
        qisqa = " ".join(n["fio"].split()[:2])
        txt += f"{em('USER', '👤')} <b>{i+1}. {html.escape(n['fio'])}</b>\n{em('DOT', '🔸')} <i>{html.escape(n['info'])}</i>\n\n"

        if voted_nid:
            belgi = "✅ " if nid_str == voted_nid else "🔒 "
            lbl = f"{belgi}{i+1}. {qisqa}" if hide else f"{belgi}{i+1}. {qisqa} ({c})"
            kb.append([btn(lbl, "already_voted", style="success" if nid_str == voted_nid else "secondary", emoji_key="CHECK" if nid_str == voted_nid else None)])
        else:
            lbl = f"{i+1}. {qisqa}" if hide else f"{i+1}. {qisqa} ({c})"
            kb.append([btn(lbl, f"v_{n['id']}", style="success", emoji_key="CHECK")])

    kb.append([btn("Orqaga", "menu", style="danger", emoji_key="BACK")])
    await push_screen(chat_id, txt, kb, msg_id)


async def show_single(chat_id, nid, msg_id=None, user_id=None):
    nom = NOMZOD_BY_ID.get(str(nid))
    if not nom:
        return
    counts = get_vote_counts()
    c = counts[str(nom["id"])]
    hide = DB.get("hide_results", False)
    ovoz_txt = "Yashirilgan" if hide else f"<b>{c} ta</b>"
    voted_nid = get_user_voted_nid(user_id, nom["kat"]) if user_id is not None else None

    txt = (
        f"{em('USER', '👤')} <b>{html.escape(nom['fio'])}</b>\n"
        f"<blockquote>{em('BINO', '🏛')} {html.escape(nom['kat'])}\n"
        f"{em('DOT', '🔸')} <i>{html.escape(nom['info'])}</i></blockquote>\n\n"
        f"{em('CHART', '📊')} Ovozlar: {ovoz_txt}\n{get_status_line()}"
    )
    if voted_nid:
        action_btn = btn("✅ Siz ovoz berdingiz", "already_voted", style="success", emoji_key="CHECK")
    else:
        action_btn = btn("Ovoz berish" if hide else f"Ovoz berish ({c})", f"v_{nom['id']}", style="success", emoji_key="CHECK")

    kb = [
        [action_btn],
        [btn("Barcha nomzodlar", f"cat_{nom['kat']}", style="primary", emoji_key="LIST")],
        [btn("Asosiy menyu", "menu", style="danger", emoji_key="BACK")]
    ]
    await push_screen(chat_id, txt, kb, msg_id)


async def show_res(chat_id, msg_id=None, is_adm=False):
    if DB.get("hide_results") and not is_adm:
        txt = (
            f"{em('WARN', '🕵️')} <b>NATIJALAR VAQTINCHA YASHIRILGAN</b>\n\n"
            f"<blockquote>{em('CLOCK', '📅')} Yakuniy natijalar <b>18-dekabr, soat 23:59</b> da e’lon qilinadi!</blockquote>\n{get_status_line()}"
        )
        kb = [[btn("Asosiy menyu", "menu", style="danger", emoji_key="BACK")]]
        await push_screen(chat_id, txt, kb, msg_id)
        return

    counts = get_vote_counts()
    txt = f"{em('CHART', '📊')} <b>JONLI NATIJALAR VA REYTING</b>\n{get_status_line()}\n\n"

    fak_items = sorted([n for n in NOMZODLAR if n["kat"] == "Fakultet yetakchilari"], key=lambda x: counts[str(x["id"])], reverse=True)
    fak_tot = sum(counts[str(n["id"])] for n in fak_items)
    txt += f"<blockquote>{em('BINO', '🏛')} <b>FAKULTETLAR FAOLLIGI REYTINGI</b> (Jami: {fak_tot})\n\n"
    for i, n in enumerate(fak_items):
        c = counts[str(n["id"])]
        p = round(c / fak_tot * 100) if fak_tot else 0
        medal = "🥇" if (i == 0 and c > 0) else ("🥈" if (i == 1 and c > 0) else ("🥉" if (i == 2 and c > 0) else f"{i+1}."))
        txt += f"{medal} <b>{html.escape(n['fak'])}</b> — {c} ({p}%)\n{make_bar(p)}\n"
    txt += "</blockquote>\n\n"

    for kat in ["Fakultet yetakchilari", "Yo‘nalish koordinatorlari"]:
        items = sorted([n for n in NOMZODLAR if n["kat"] == kat], key=lambda x: counts[str(x["id"])], reverse=True)
        tot = sum(counts[str(n["id"])] for n in items)
        txt += f"<blockquote>{em('TROPHY', '🏆')} <b>{html.escape(kat).upper()}</b> (Jami: {tot})\n\n"
        for i, n in enumerate(items):
            c = counts[str(n["id"])]
            p = round(c / tot * 100) if tot else 0
            qisqa = " ".join(n["fio"].split()[:2])
            icon = em("TROPHY", "🏆") if (i == 0 and c > 0) else em("DOT", "•")
            txt += f"{icon} <b>{html.escape(qisqa)}</b> — <b>{p}%</b> ({c})\n{make_bar(p)}\n"
        txt += "</blockquote>\n\n"

    kb = [
        [btn("Yangilash", "results", style="primary", emoji_key="PLUS1")],
        [btn("Do‘stlarga ulashish", switch_inline="TSTU Yoshlar ittifoqi saylovining jonli natijalarini kuzating!", style="success", emoji_key="USER")],
        [btn("Asosiy menyu", "menu", style="danger", emoji_key="BACK")]
    ]
    await push_screen(chat_id, txt, kb, msg_id)


async def show_adm(chat_id, msg_id=None):
    counts = get_vote_counts()
    total_active = sum(counts.values())
    total_revoked = sum(1 for r in DB["records"] if r["status"] == "revoked")
    hide_lbl = "Natijani ko‘rsatish" if DB.get("hide_results") else "Natijani yashirish"
    txt = (
        f"{em('ANNOUNCE', '⚙️')} <b>ADMIN PANELI</b>\n\n"
        f"<blockquote>✅ Faol: <b>{total_active}</b> | 🚫 Bekor: <b>{total_revoked}</b>\n{get_status_line()}</blockquote>\n"
        f"<i>Buyruqlar: /hisobot, /yashirish</i>"
    )
    kb = [
        [btn("Nomzodlar havolalari (Nusxalash)", "adm_links", style="primary", emoji_key="LIST")],
        [btn("Excel (CSV) hisobot", "adm_csv", style="primary", emoji_key="CHART")],
        [btn(hide_lbl, "adm_toggle_hide", style="primary", emoji_key="WARN")],
        [
            btn("Saylovni yopish", "adm_close", style="danger", emoji_key="WARN"),
            btn("Saylovni ochish", "adm_open", style="success", emoji_key="CHECK")
        ],
        [btn("Asosiy menyu", "menu", style="danger", emoji_key="BACK")]
    ]
    await push_screen(chat_id, txt, kb, msg_id)


async def ask_sub(chat_id, fname, msg_id=None, next_cb="menu"):
    txt = (
        f"Assalomu alaykum, <b>{html.escape(fname)}</b>! Xush kelibsiz!\n\n"
        f"{em('WARN', '⚠️')} Ovoz berish uchun rasmiy kanalimizga obuna bo‘ling:"
    )
    kb = [
        [btn("Kanalga o‘tish", url="https://t.me/tstu_yoshlarittifoqi", style="primary", emoji_key="ANNOUNCE")],
        [btn("Obuna bo‘ldim", callback_data=next_cb, style="success", emoji_key="CHECK")]
    ]
    await push_screen(chat_id, txt, kb, msg_id)


async def send_csv(chat_id):
    out = io.StringIO()
    writer = csv.writer(out, delimiter=";")
    writer.writerow(["Vaqt", "User ID", "Username", "Ism", "Yo'nalish", "Nomzod", "Holati", "Tekshiruv"])
    for r in DB["records"]:
        holat = "Faol" if r["status"] == "active" else "Bekor qilingan"
        writer.writerow([r["time"], r["user_id"], r["username"], r["full_name"], r["kat"], r["nomzod_fio"], holat, r.get("flag", "Toza")])

    boundary = uuid.uuid4().hex
    body = b"".join([
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"chat_id\"\r\n\r\n{chat_id}\r\n".encode(),
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"caption\"\r\n\r\n📊 Saylov hisoboti\r\n".encode(),
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"document\"; filename=\"Saylov_{now_uz().strftime('%d_%m')}.csv\"\r\nContent-Type: text/csv\r\n\r\n".encode(),
        out.getvalue().encode("utf-8-sig"),
        f"\r\n--{boundary}--\r\n".encode()
    ])
    headers = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
    try:
        async with session.post(f"{URL}/sendDocument", data=body, headers=headers) as resp:
            await resp.json()
    except Exception:
        pass


async def handle_update(upd):
    if "message" in upd:
        msg = upd["message"]
        cid = msg["chat"]["id"]
        uid = str(msg["from"]["id"])
        fname = msg["from"].get("first_name", "Talaba")
        txt = msg.get("text", "").strip()
        is_adm = (cid == DB["admin"])

        if txt == "/admin" and not DB["admin"]:
            DB["admin"] = cid
            schedule_save()
            await api("sendMessage", {"chat_id": cid, "text": f"{em('CHECK', '✅')} <b>Admin etib tayinlandingiz!</b>", "parse_mode": "HTML"})
            await show_adm(cid)
            return

        if is_adm:
            if txt == "/admin":
                await show_adm(cid)
                return
            if txt == "/hisobot":
                await send_csv(cid)
                return
            if txt == "/yashirish":
                DB["hide_results"] = not DB["hide_results"]
                schedule_save()
                await api("sendMessage", {"chat_id": cid, "text": f"✅ Natijalar {'yashirildi 🕵️' if DB['hide_results'] else 'ochildi 👁'}"})
                return

        if txt.startswith("/start nomzod_"):
            nid = txt.replace("/start nomzod_", "").strip()
            if is_adm or not MAJBURIY_TEKSHIRUV:
                await show_single(cid, nid, user_id=uid)
            elif not await check_sub(uid):
                await ask_sub(cid, fname, next_cb=f"open_{nid}")
            else:
                await show_single(cid, nid, user_id=uid)
            return

        if txt == "/start":
            if is_adm:
                await main_menu(cid, fname, is_adm=True)
                return
            if not MAJBURIY_TEKSHIRUV:
                await main_menu(cid, fname)
            elif not await check_sub(uid):
                await ask_sub(cid, fname, next_cb="menu")
            else:
                await main_menu(cid, fname)
        elif txt == "/ovoz":
            await main_menu(cid, fname, is_adm=is_adm)
        elif txt == "/natija":
            await show_res(cid, is_adm=is_adm)
        elif txt == "/malumot":
            await show_info(cid)

    elif "callback_query" in upd:
        cb = upd["callback_query"]
        cid = cb["message"]["chat"]["id"]
        mid = cb["message"]["message_id"]
        uid = str(cb["from"]["id"])
        fname = cb["from"].get("first_name", "Talaba")
        uname = f"@{cb['from']['username']}" if cb["from"].get("username") else "Yo‘q"
        d = cb["data"]
        is_adm = (cid == DB["admin"])

        if d != "already_voted" and not d.startswith("v_"):
            await answer_cb(cb["id"])

        if MAJBURIY_TEKSHIRUV and not is_adm and not await check_sub(uid):
            await answer_cb(cb["id"])
            await ask_sub(cid, fname, mid, next_cb=d if d != "menu" else "menu")
            return

        if d == "menu":
            await main_menu(cid, fname, mid, is_adm)
            return
        if d == "info_page":
            await show_info(cid, mid)
            return
        if d.startswith("open_"):
            await show_single(cid, d.replace("open_", ""), mid, user_id=uid)
            return
        if d.startswith("cat_"):
            await show_cand(cid, mid, d[4:], user_id=uid)
            return
        if d == "already_voted":
            await answer_cb(cb["id"], "Siz ovoz berdingiz! Qayta ovoz berish mumkin emas.", True)
            return
        if d.startswith("v_"):
            if DB.get("closed"):
                await answer_cb(cb["id"], "🔒 Saylov yakunlangan!", True)
                return
            nid = d[2:]
            nom = NOMZOD_BY_ID.get(nid)
            if not nom:
                await answer_cb(cb["id"])
                return
            if get_user_voted_nid(uid, nom["kat"]):
                await answer_cb(cb["id"], "Siz ovoz berdingiz! Qayta ovoz berish mumkin emas.", True)
                await show_cand(cid, mid, nom["kat"], user_id=uid)
                return

            DB["records"].append({
                "user_id": str(uid),
                "username": uname,
                "full_name": fname,
                "kat": nom["kat"],
                "nomzod_id": nom["id"],
                "nomzod_fio": nom["fio"],
                "time": now_uz().strftime("%Y-%m-%d %H:%M:%S"),
                "ts": now_uz().timestamp(),
                "status": "active",
                "flag": "Toza"
            })
            schedule_save()
            await answer_cb(cb["id"], "Siz ovoz berdingiz!", True)
            await show_cand(cid, mid, nom["kat"], user_id=uid)
        elif d == "results":
            await show_res(cid, mid, is_adm)
        elif is_adm:
            if d == "admin_panel":
                await show_adm(cid, mid)
            elif d == "adm_links":
                txt = f"{em('LIST', '🔗')} <b>NOMZODLARNING SHAXSIY HAVOLALARI</b>\n\n<i>Nusxalash uchun nomzod tugmasini bosing:</i>"
                kb = [[btn(f"{n['id']}. {' '.join(n['fio'].split()[:2])} — Nusxalash", copy_text=f"https://t.me/tstu_yetakchi_bot?start=nomzod_{n['id']}", style="primary", emoji_key="CHECK")] for n in NOMZODLAR]
                kb.append([btn("Admin panelga qaytish", "admin_panel", style="danger", emoji_key="BACK")])
                await api("sendMessage", {"chat_id": cid, "text": txt, "parse_mode": "HTML", "reply_markup": json.dumps({"inline_keyboard": kb})})
            elif d == "adm_csv":
                await send_csv(cid)
            elif d == "adm_toggle_hide":
                DB["hide_results"] = not DB["hide_results"]
                schedule_save()
                await show_adm(cid, mid)
            elif d == "adm_close":
                DB["closed"] = True
                schedule_save()
                await show_adm(cid, mid)
            elif d == "adm_open":
                DB["closed"] = False
                schedule_save()
                await show_adm(cid, mid)


# ==================== RENDER PORT & BOT LOOP ====================
async def health_check(request):
    return web.Response(text="TSTU Saylov Bot ishlayapti!")


async def bot_loop():
    global session
    load_db()
    async with aiohttp.ClientSession() as sess:
        session = sess
        offset = 0
        print("Bot Render’da maksimal tezlik rejimida ishga tushdi!")
        while True:
            try:
                res = await api("getUpdates", {"offset": offset, "timeout": 3, "limit": 100})
                updates = res.get("result", [])
                tasks = []
                for upd in updates:
                    offset = upd["update_id"] + 1
                    tasks.append(asyncio.create_task(handle_update(upd)))
                if tasks:
                    await asyncio.gather(*tasks)
            except Exception as e:
                print("Loop xatosi:", e)
            await asyncio.sleep(0.01)


async def start_services():
    app = web.Application()
    app.router.add_get("/", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    print(f"Web server {port}-portda ishga tushdi!")
    await bot_loop()


if __name__ == "__main__":
    asyncio.run(start_services())

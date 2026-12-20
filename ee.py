import asyncio
import sqlite3
import logging
import time
import json
import os
import re
import shutil
import hashlib
import html
import random
from urllib.parse import quote
from datetime import datetime, timedelta
from typing import Optional, List, Tuple, Dict, Any

import aiohttp
from aiohttp import web
from aiogram import Bot, Dispatcher, F, BaseMiddleware
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, Message, BufferedInputFile, ErrorEvent
)

# ==============================================================================
# 1. BOT CONFIGURATION & CONSTANTS
# ==============================================================================
BOT_TOKEN = os.environ.get("BOT_TOKEN", "9228841450:AAHSojDmlVIjIQjYKFNhQ_sItNSQJnoqqKE")
BOT_USERNAME = os.environ.get("BOT_USERNAME", "@pgsaminstore_bot")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "8865667140"))
ADMIN_CONTACT = os.environ.get("ADMIN_CONTACT", "@pgsamin")

DB_FILE = os.environ.get("DB_FILE", "Cuibcc.db")
BACKUP_DIR = os.environ.get("BACKUP_DIR", "backups")

VIP_DISCOUNT_PERCENTAGE = 0.0
VIP_PRICE_INR = 0.0

# --- SGVIP Payment Gateway ---
SGVIP_API_TOKEN = os.environ.get("SGVIP_API_TOKEN", "")
SGVIP_CREATE_ORDER_URL = "https://sgvip.site/api/create-order"
SGVIP_CHECK_STATUS_URL = "https://sgvip.site/api/check-order-status"
SGVIP_ORDER_TIMEOUT_MINUTES = 10
SGVIP_REDIRECT_URL = "https://t.me/pgsaminstore_bot"

# --- Panel Platform API v1 Supplier (2-Tier Stock Fulfillment: Live Fallback) ---
RESELLER_API_URL = os.environ.get("PANEL_API_BASE", os.environ.get("RESELLER_API_URL", "https://anixmodspanel.lol")).rstrip("/")
RESELLER_API_KEY = os.environ.get("PANEL_API_KEY", os.environ.get("RESELLER_API_KEY", "")).strip()
RESELLER_MASTER_KEY = os.environ.get("RESELLER_MASTER_KEY", "")
RESELLER_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)
RESELLER_API_TIMEOUT = 25

DEFAULT_USDT_TO_INR = float(os.environ.get("USDT_TO_INR", "97.0"))

WELCOME_STICKER_ID = "CAACAgIAAxkBAAEU-WZmH_..."

FIXED_CATEGORIES = [
    "ANDROID NON ROOT PANEL",
    "ANDROID ROOT PANEL",
    "PC PANEL",
    "IOS PANEL",
    "OTHER"
]

# Telegram Premium Custom Emoji IDs
DEFAULT_EMOJIS = {
    'product_store': '5312361253610475399',
    'profile': '5258011929993026890',
    'add_balance': '5985630530111020079',
    'history': '6032594876506312598',
    'support': '5967280668885913944',
    'store_title': '5994502837327892086',
    'back': '5877536313623711363',
    'upi': '5807750375033278838',
    'reseller': '5886505193180239900',
    'tutorial': '6005986106703613755',
    'telegram': '5875465628285931233',
    'whatsapp': '5954224165874569584',
    'welcome': '5994502837327892086',
    'language': '5312361253610475399',
    'lucky_draw': '5377624166436445368',
    'referral': '5474625972751837256',
    'category_android_non_root': '6161172706856282588',
    'category_android_root': '6161449831031118974',
    'category_pc': '5350554349074391003',
    'category_ios': '5312361253610475399',
    'category_other': '5994502837327892086',
    'grid_id': '5474625972751837256',
    'name': '5215399540814781035',
    'account_level': '6129584162992034014',
    'regular_user': '5904630315946611415',
    'wallet': '6210859306602995217',
    'current_balance': '5316711376876485361',
    'global_stats': '6161437856662298090',
    'total_orders': '6160968017304888311',
    'total_spent': '5197503331215361533',
    'joined_grid': '5433614043006903194',
    'info_icon': '6037421444789440735',
    'check_icon': '6161241250239356403',
    'checkbox_icon': '6161437856662298090',
    'shield_icon': '6086672466132865380',
    'money_icon': '5890848474563352982',
    'redeem_icon': '5377624166436445368',
    'wallet_left': '6210859306602995217',
    'wallet_right': '5305699699204837855',
    'point_down': '6161302621027049305',
}

PREMIUM_FALLBACK_CHARS = {
    "shop": "•",
    "profile": "•",
    "add_balance": "•",
    "tutorials": "•",
    "support": "•",
    "reseller": "•",
    "refer": "•",
    "lucky_draw": "•",
    "language": "•",
    "back": "‹",
}

# ==============================================================================
# 1B. MULTI-LANGUAGE DICTIONARY (8 LANGUAGES)
# ==============================================================================
SUPPORTED_LANGUAGES: Dict[str, str] = {
    "en": "English",
    "bn": "বাংলা",
    "hi": "हिन्दी",
    "es": "Español",
    "ar": "العربية",
    "pt": "Português",
    "ru": "Русский",
    "fr": "Français",
}

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "en": {
        "btn_shop": "Shop Now",
        "btn_profile": "My Profile",
        "btn_add_balance": "Add Balance",
        "btn_tutorials": "How to Use",
        "btn_support": "Support",
        "btn_reseller": "Upgrade to Reseller",
        "btn_language": "Language",
        "btn_lucky_draw": "Lucky Draw",
        "btn_refer": "Refer & Earn",
        "btn_spin_now": "Spin & Win Now",
        "btn_share_link": "Share Referral Link",
        "btn_back": "Back to Main Menu",
        "btn_upi_pay": "UPI PAY (INR)",
        "btn_usd_pay": "USD PAY (Global)",
        "btn_custom_usd": "Custom USD",
        "btn_custom_inr": "Custom Amount",
        "btn_pay_now": "Pay Now",
        "btn_verify_payment": "Verify Payment",
        "btn_cancel_txn": "Cancel Transaction",
        "btn_redeem": "Redeem Promo Code",
        "btn_watch_video": "Watch Video Tutorial",
        "btn_contact_tg": "Contact on Telegram",
        "btn_contact_wa": "Contact on WhatsApp",
        "btn_open_ticket": "Open Ticket",
        "btn_my_tickets": "My Tickets",
        "start_menu": (
            "{store_title} <b>PG PANEL STORE</b> {store_title}\n\n"
            "{product_store} <b>Shop Now</b> : All keys & instant delivery\n"
            "{profile} <b>My Profile</b> : Check your account & purchase history\n"
            "{add_balance} <b>Add Balance</b> : Deposit INR / USD securely\n"
            "{tutorial} <b>How to Use</b> : View tutorial & bot guide\n"
            "{support} <b>Support</b> : Get help from support admin\n"
            "{lucky_draw} <b>Lucky Draw</b> : Spin daily & win free balance\n"
            "{referral} <b>Refer & Earn</b> : Invite friends & earn 5% commission"
        ),
        "add_balance_menu": (
            "{add_balance} <b>ADD BALANCE</b> {info_icon}\n\n"
            "{info_icon} Select your preferred payment method. {check_icon}\n\n"
            "┣ {upi} UPI — Fast Indian payments {checkbox_icon}\n"
            "┗ {money_icon} USD — International / All countries {checkbox_icon}\n\n"
            "{shield_icon} Payments are verified before credit. {check_icon}"
        ),
        "usd_menu_title": "<b>USD BALANCE (ALL COUNTRIES)</b>",
        "usd_menu_select": "Select USD amount to submit for verification:",
        "usd_rate_line": "<b>Exchange Rate:</b> 1 USD = ₹{rate:.2f}",
        "usd_added_title": "<b>USD BALANCE APPROVED & ADDED!</b>",
        "select_language_title": "<b>SELECT YOUR LANGUAGE</b>",
        "language_changed": "Language updated!",
        "lucky_draw_title": "<b>DAILY LUCKY DRAW</b>",
        "lucky_draw_desc": "Test your luck and win instant wallet balance every day!",
        "refer_title": "<b>REFER & EARN PROGRAM</b>",
        "refer_desc": "Share your invite link with friends. Earn signup bonus & 5% commission on their purchases!",
    },
    "bn": {
        "btn_shop": "এখনই কিনুন",
        "btn_profile": "আমার প্রোফাইল",
        "btn_add_balance": "ব্যালেন্স যোগ করুন",
        "btn_tutorials": "ব্যবহারবিধি",
        "btn_support": "সাপোর্ট",
        "btn_reseller": "রিসেলার আপগ্রেড",
        "btn_language": "ভাষা",
        "btn_lucky_draw": "লাকি ড্র",
        "btn_refer": "রেফার ও আয়",
        "btn_spin_now": "এখনই স্পিন করুন",
        "btn_share_link": "রেফার লিংক শেয়ার করুন",
        "btn_back": "মূল মেনুতে ফিরুন",
        "btn_upi_pay": "UPI পেমেন্ট (INR)",
        "btn_usd_pay": "USD পেমেন্ট (গ্লোবাল)",
        "btn_custom_usd": "কাস্টম USD",
        "btn_custom_inr": "কাস্টম পরিমাণ",
        "btn_pay_now": "এখনই পে করুন",
        "btn_verify_payment": "পেমেন্ট যাচাই করুন",
        "btn_cancel_txn": "লেনদেন বাতিল করুন",
        "btn_redeem": "প্রোমো কোড রিডিম",
        "btn_watch_video": "ভিডিও টিউটোরিয়াল দেখুন",
        "btn_contact_tg": "টেলিগ্রামে যোগাযোগ",
        "btn_contact_wa": "হোয়াটসঅ্যাপে যোগাযোগ",
        "btn_open_ticket": "টিকিট খুলুন",
        "btn_my_tickets": "আমার টিকিট",
        "start_menu": (
            "{store_title} <b>PG PANEL STORE</b> {store_title}\n\n"
            "{product_store} <b>এখনই কিনুন</b> : সব কি ও তাৎক্ষণিক ডেলিভারি\n"
            "{profile} <b>আমার প্রোফাইল</b> : অ্যাকাউন্ট ও অর্ডার হিস্ট্রি দেখুন\n"
            "{add_balance} <b>ব্যালেন্স যোগ করুন</b> : নিরাপদে INR / USD জমা দিন\n"
            "{tutorial} <b>ব্যবহারবিধি</b> : গাইড ও টিউটোরিয়াল দেখুন\n"
            "{support} <b>সাপোর্ট</b> : অ্যাডমিনের সাহায্য নিন\n"
            "{lucky_draw} <b>লাকি ড্র</b> : প্রতিদিন স্পিন করে ফ্রি ব্যালেন্স জিতুন\n"
            "{referral} <b>রেফার ও আয়</b> : বন্ধুদের আমন্ত্রণ জানান ও ৫% কমিশন পান"
        ),
        "add_balance_menu": (
            "{add_balance} <b>ব্যালেন্স যোগ করুন</b> {info_icon}\n\n"
            "{info_icon} আপনার পছন্দের পেমেন্ট মাধ্যম বেছে নিন। {check_icon}\n\n"
            "┣ {upi} UPI — দ্রুত ভারতীয় পেমেন্ট {checkbox_icon}\n"
            "┗ {money_icon} USD — আন্তর্জাতিক / সব দেশ {checkbox_icon}\n\n"
            "{shield_icon} ক্রেডিটের আগে পেমেন্ট যাচাই করা হয়। {check_icon}"
        ),
        "usd_menu_title": "<b>USD ব্যালেন্স (সব দেশ)</b>",
        "usd_menu_select": "যাচাইয়ের জন্য USD পরিমাণ নির্বাচন করুন:",
        "usd_rate_line": "<b>এক্সচেঞ্জ রেট:</b> 1 USD = ₹{rate:.2f}",
        "usd_added_title": "<b>USD ব্যালেন্স অনুমোদিত ও যুক্ত হয়েছে!</b>",
        "select_language_title": "<b>আপনার ভাষা নির্বাচন করুন</b>",
        "language_changed": "ভাষা পরিবর্তন হয়েছে!",
        "lucky_draw_title": "<b>দৈনিক লাকি ড্র</b>",
        "lucky_draw_desc": "ভাগ্য পরীক্ষা করুন এবং প্রতিদিন ওয়ালেট ব্যালেন্স জিতুন!",
        "refer_title": "<b>রেফার ও আয় প্রোগ্রাম</b>",
        "refer_desc": "বন্ধুদের সাথে লিংক শেয়ার করুন। সাইনআপ বোনাস ও কেনাকাটায় ৫% কমিশন পান!",
    },
    "hi": {
        "btn_shop": "अभी खरीदें",
        "btn_profile": "मेरी प्रोफ़ाइल",
        "btn_add_balance": "बैलेंस जोड़ें",
        "btn_tutorials": "कैसे इस्तेमाल करें",
        "btn_support": "सपोर्ट",
        "btn_reseller": "रीसेलर अपग्रेड",
        "btn_language": "भाषा",
        "btn_lucky_draw": "लकी ड्रॉ",
        "btn_refer": "रेफ़र और कमाएं",
        "btn_spin_now": "अभी स्पिन करें",
        "btn_share_link": "रेफ़रल लिंक शेयर करें",
        "btn_back": "मुख्य मेनू में जाएं",
        "btn_upi_pay": "UPI पे (INR)",
        "btn_usd_pay": "USD पे (ग्लोबल)",
        "btn_custom_usd": "कस्टम USD",
        "btn_custom_inr": "कस्टम राशि",
        "btn_pay_now": "अभी भुगतान करें",
        "btn_verify_payment": "भुगतान सत्यापित करें",
        "btn_cancel_txn": "लेनदेन रद्द करें",
        "btn_redeem": "प्रोमो कोड रिडीम करें",
        "btn_watch_video": "वीडियो ट्यूटोरियल देखें",
        "btn_contact_tg": "टेलीग्राम पर संपर्क करें",
        "btn_contact_wa": "व्हाट्सएप पर संपर्क करें",
        "btn_open_ticket": "टिकट खोलें",
        "btn_my_tickets": "मेरे टिकट",
        "start_menu": (
            "{store_title} <b>PG PANEL STORE</b> {store_title}\n\n"
            "{product_store} <b>अभी खरीदें</b> : सभी कीज़ और तुरंत डिलीवरी\n"
            "{profile} <b>मेरी प्रोफ़ाइल</b> : खाता और खरीद इतिहास देखें\n"
            "{add_balance} <b>बैलेंस जोड़ें</b> : सुरक्षित INR / USD जमा करें\n"
            "{tutorial} <b>कैसे इस्तेमाल करें</b> : गाइड और ट्यूटोरियल देखें\n"
            "{support} <b>सपोर्ट</b> : एडमिन से मदद लें\n"
            "{lucky_draw} <b>लकी ड्रॉ</b> : रोज़ स्पिन करें और मुफ़्त बैलेंस जीतें\n"
            "{referral} <b>रेफ़र और कमाएं</b> : दोस्तों को बुलाएं और 5% कमीशन पाएं"
        ),
        "select_language_title": "<b>अपनी भाषा चुनें</b>",
        "language_changed": "भाषा बदल गई!",
    },
    "es": {
        "btn_shop": "Comprar ahora",
        "btn_profile": "Mi perfil",
        "btn_add_balance": "Añadir saldo",
        "btn_tutorials": "Cómo usar",
        "btn_support": "Soporte",
        "btn_reseller": "Mejorar a revendedor",
        "btn_language": "Idioma",
        "btn_lucky_draw": "Sorteo",
        "btn_refer": "Referir y ganar",
        "btn_back": "Volver al menú",
        "select_language_title": "<b>SELECCIONA TU IDIOMA</b>",
        "language_changed": "¡Idioma actualizado!",
    },
    "ar": {
        "btn_shop": "تسوق الآن",
        "btn_profile": "ملفي الشخصي",
        "btn_add_balance": "إضافة رصيد",
        "btn_tutorials": "كيفية الاستخدام",
        "btn_support": "الدعم",
        "btn_reseller": "ترقية إلى موزع",
        "btn_language": "اللغة",
        "btn_lucky_draw": "السحب المحظوظ",
        "btn_refer": "إحالة وربح",
        "btn_back": "العودة للقائمة الرئيسية",
        "select_language_title": "<b>اختر لغتك</b>",
        "language_changed": "تم تحديث اللغة!",
    },
    "pt": {
        "btn_shop": "Comprar agora",
        "btn_profile": "Meu perfil",
        "btn_add_balance": "Adicionar saldo",
        "btn_tutorials": "Como usar",
        "btn_support": "Suporte",
        "btn_reseller": "Virar revendedor",
        "btn_language": "Idioma",
        "btn_lucky_draw": "Sorteio",
        "btn_refer": "Indique e ganhe",
        "btn_back": "Voltar ao menu",
        "select_language_title": "<b>SELECIONE SEU IDIOMA</b>",
        "language_changed": "Idioma atualizado!",
    },
    "ru": {
        "btn_shop": "Купить сейчас",
        "btn_profile": "Мой профиль",
        "btn_add_balance": "Пополнить баланс",
        "btn_tutorials": "Как пользоваться",
        "btn_support": "Поддержка",
        "btn_reseller": "Стать реселлером",
        "btn_language": "Язык",
        "btn_lucky_draw": "Розыгрыш",
        "btn_refer": "Рефералы",
        "btn_back": "В главное меню",
        "select_language_title": "<b>ВЫБЕРИТЕ ЯЗЫК</b>",
        "language_changed": "Язык обновлён!",
    },
    "fr": {
        "btn_shop": "Acheter",
        "btn_profile": "Mon profil",
        "btn_add_balance": "Ajouter un solde",
        "btn_tutorials": "Comment utiliser",
        "btn_support": "Support",
        "btn_reseller": "Passer revendeur",
        "btn_language": "Langue",
        "btn_lucky_draw": "Tirage au sort",
        "btn_refer": "Parrainage",
        "btn_back": "Retour au menu",
        "select_language_title": "<b>CHOISISSEZ VOTRE LANGUE</b>",
        "language_changed": "Langue mise à jour !",
    },
}

for _code in SUPPORTED_LANGUAGES:
    if _code not in TRANSLATIONS:
        TRANSLATIONS[_code] = dict(TRANSLATIONS["en"])
    else:
        for _k, _v in TRANSLATIONS["en"].items():
            TRANSLATIONS[_code].setdefault(_k, _v)

log_handlers: List[logging.Handler] = [logging.StreamHandler()]
try:
    log_handlers.insert(0, logging.FileHandler("bot_activity.log"))
except Exception:
    pass

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=log_handlers
)
logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
dp = Dispatcher()

_CB_MAP: Dict[str, str] = {}
_HTTP_SESSION: Optional[aiohttp.ClientSession] = None
_DB_LOCK = asyncio.Lock()
_SETTINGS_CACHE: Dict[str, Tuple[float, str]] = {}
_SETTINGS_TTL = 10.0
_USER_META_CACHE: Dict[int, Tuple[float, Dict[str, Any]]] = {}
_USER_META_TTL = 5.0
_BOT_USERNAME_CACHE: Optional[str] = None


async def resolve_bot_username() -> str:
    global _BOT_USERNAME_CACHE
    if _BOT_USERNAME_CACHE:
        return _BOT_USERNAME_CACHE
    env_uname = (BOT_USERNAME or "").strip().lstrip("@")
    try:
        me = await bot.get_me()
        if me and me.username:
            _BOT_USERNAME_CACHE = me.username.strip()
            return _BOT_USERNAME_CACHE
    except Exception:
        pass
    _BOT_USERNAME_CACHE = env_uname or "pgsaminstore_bot"
    return _BOT_USERNAME_CACHE


@dp.errors()
async def global_error_handler(error_event: ErrorEvent):
    exception = error_event.exception
    logger.exception(f"Unhandled update error: {exception}")
    update = error_event.update
    cb = getattr(update, "callback_query", None)
    if cb:
        try:
            await cb.answer("Something went wrong. Please try again.", show_alert=True)
        except Exception:
            pass


async def safe_edit_message(
    call: CallbackQuery,
    text: str,
    reply_markup: Optional[InlineKeyboardMarkup] = None,
    parse_mode: str = "HTML",
    disable_web_page_preview: bool = True
) -> None:
    try:
        await call.message.edit_text(
            text,
            reply_markup=reply_markup,
            parse_mode=parse_mode,
            disable_web_page_preview=disable_web_page_preview
        )
    except Exception as e:
        err_str = str(e).lower()
        if "message is not modified" in err_str:
            return
        logger.warning(f"edit_text fallback to answer: {e}")
        try:
            await call.message.answer(
                text,
                reply_markup=reply_markup,
                parse_mode=parse_mode,
                disable_web_page_preview=disable_web_page_preview
            )
        except Exception as e2:
            logger.error(f"safe_edit_message failed: {e2}")


async def get_http_session() -> aiohttp.ClientSession:
    global _HTTP_SESSION
    if _HTTP_SESSION is None or _HTTP_SESSION.closed:
        timeout = aiohttp.ClientTimeout(total=RESELLER_API_TIMEOUT)
        connector = aiohttp.TCPConnector(limit=100, ttl_dns_cache=300)
        _HTTP_SESSION = aiohttp.ClientSession(timeout=timeout, connector=connector)
    return _HTTP_SESSION


def invalidate_user_cache(user_id: int) -> None:
    _USER_META_CACHE.pop(user_id, None)


def get_user_meta(user_id: int) -> Dict[str, Any]:
    now = time.monotonic()
    cached = _USER_META_CACHE.get(user_id)
    if cached and (now - cached[0]) < _USER_META_TTL:
        return cached[1]
    row = db_query(
        "SELECT is_banned, is_reseller, language FROM users WHERE user_id=?",
        (user_id,), fetchone=True, commit=False
    )
    meta = {
        "is_banned": bool(row and row[0] == 1),
        "is_reseller": bool(row and row[1]),
        "language": (row[2] if row and row[2] in TRANSLATIONS else "en"),
    }
    _USER_META_CACHE[user_id] = (now, meta)
    return meta


def make_cb(prefix: str, value: str) -> str:
    candidate = f"{prefix}{value}"
    if len(candidate.encode("utf-8")) <= 64:
        _CB_MAP[candidate] = value
        return candidate
    digest = hashlib.md5(value.encode("utf-8")).hexdigest()[:12]
    token = f"{prefix}h_{digest}"
    _CB_MAP[token] = value
    return token


def resolve_cb(data: str, prefix: str) -> str:
    if data in _CB_MAP:
        return _CB_MAP[data]
    return data.split(prefix, 1)[1] if data.startswith(prefix) else data


def btn(
    text: str,
    callback_data: Optional[str] = None,
    url: Optional[str] = None,
    icon_custom_emoji_id: Optional[str] = None,
    style: Optional[str] = None
) -> InlineKeyboardButton:
    kwargs: Dict[str, Any] = {"text": text}
    if callback_data is not None:
        if len(callback_data.encode("utf-8")) > 64:
            digest = hashlib.md5(callback_data.encode("utf-8")).hexdigest()[:16]
            short_cb = f"cb_{digest}"
            _CB_MAP[short_cb] = callback_data
            callback_data = short_cb
        kwargs["callback_data"] = callback_data
    if url is not None:
        kwargs["url"] = url
    return InlineKeyboardButton(**kwargs)


def fmt_curr(amount: float) -> str:
    return f"₹{amount:,.2f}"


def fmt_usd(amount: float) -> str:
    return f"${amount:,.2f}"


def safe_float(val, default=0.0):
    if val is None or val == "":
        return default
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


def safe_int(val, default=0):
    if val is None or val == "":
        return default
    try:
        return int(val)
    except (ValueError, TypeError):
        return default


# ==============================================================================
# 2. DATABASE, LANGUAGE, USD RATE & EMOJI FUNCTIONS
# ==============================================================================
def _connect_db() -> sqlite3.Connection:
    db_dir = os.path.dirname(DB_FILE)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    conn = sqlite3.connect(DB_FILE, timeout=30.0)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA temp_store=MEMORY;")
    conn.execute("PRAGMA busy_timeout=30000;")
    return conn


def db_query(query: str, params: tuple = (), fetchone: bool = False, fetchall: bool = False, commit: bool = True) -> Any:
    conn = _connect_db()
    c = conn.cursor()
    try:
        c.execute(query, params)
        if fetchone:
            res = c.fetchone()
        elif fetchall:
            res = c.fetchall()
        else:
            res = None
        if commit:
            conn.commit()
        return res
    except Exception as e:
        logger.error(f"DB Error: {e} | Query: {query} | Params: {params}")
        if commit:
            conn.rollback()
        return None
    finally:
        conn.close()


def get_setting(key: str, default: str = "") -> str:
    now = time.monotonic()
    cached = _SETTINGS_CACHE.get(key)
    if cached and (now - cached[0]) < _SETTINGS_TTL:
        return cached[1]
    val = db_query("SELECT value FROM settings WHERE key=?", (key,), fetchone=True, commit=False)
    result = val[0] if val and val[0] is not None else default
    _SETTINGS_CACHE[key] = (now, result)
    return result


def set_setting(key: str, value: str) -> None:
    db_query("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
    _SETTINGS_CACHE[key] = (time.monotonic(), value)


def get_usd_rate() -> float:
    rate = safe_float(get_setting("usd_rate", str(DEFAULT_USDT_TO_INR)), DEFAULT_USDT_TO_INR)
    return rate if rate > 0 else DEFAULT_USDT_TO_INR


def get_binance_id() -> str:
    val = get_setting("binance_id", "") or get_setting("binance_address", "")
    return val.strip() if val else f"Not set yet — contact {ADMIN_CONTACT}"


def log_activity(user_id: int, action: str, details: str = "") -> None:
    try:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db_query(
            "INSERT INTO activity_logs (user_id, action, details, timestamp) VALUES (?, ?, ?, ?)",
            (user_id, action, details, timestamp)
        )
    except Exception as e:
        logger.error(f"Failed to log activity: {e}")


def get_user_lang(user_id: Optional[int]) -> str:
    if not user_id:
        return "en"
    return get_user_meta(user_id)["language"]


def set_user_lang(user_id: int, lang_code: str) -> str:
    code = lang_code if lang_code in TRANSLATIONS else "en"
    db_query("UPDATE users SET language=? WHERE user_id=?", (code, user_id))
    invalidate_user_cache(user_id)
    return code


def tr(key: str, lang: str = "en", **kwargs) -> str:
    lang_pack = TRANSLATIONS.get(lang, TRANSLATIONS["en"])
    template = lang_pack.get(key) or TRANSLATIONS["en"].get(key, key)
    if kwargs:
        try:
            return template.format(**kwargs)
        except KeyError:
            return template
    return template


def get_emoji_icon(slot: str, default_id: Optional[str] = None) -> str:
    stored = get_setting(f"emoji_{slot}", "")
    return stored if stored and stored.isdigit() else (default_id or DEFAULT_EMOJIS.get(slot, ""))


def get_emoji(slot: str, default_id: Optional[str] = None) -> str:
    emoji_id = get_emoji_icon(slot, default_id)
    fallback = PREMIUM_FALLBACK_CHARS.get(slot, "•")
    if emoji_id:
        return f'<tg-emoji emoji-id="{emoji_id}">{fallback}</tg-emoji>'
    return fallback


def sync_product_stock(prod_id: int) -> int:
    row = db_query(
        "SELECT COUNT(*) FROM product_keys WHERE product_id=? AND is_used=0",
        (prod_id,), fetchone=True, commit=False
    )
    unused_count = int(row[0]) if row else 0
    db_query("UPDATE products SET stock=? WHERE id=?", (unused_count, prod_id))
    return unused_count


# ==============================================================================
# 2B. PANEL FOLDER & DURATION NORMALIZATION (M-HACK & ALL PANELS)
# ==============================================================================
_DURATION_TOKEN_RE = re.compile(
    r"(?:\s*[-–|•:/@()\[\]]*\s*)?\b(\d+(?:\.\d+)?)\s*(hours?|hrs?|hr|h|days?|d|weeks?|w|months?|mos?|mo|years?|yrs?|yr|y)\b",
    re.IGNORECASE,
)


def _normalize_duration_label(num_str: str, unit_str: str) -> str:
    num_val = float(num_str)
    n = int(num_val) if num_val.is_integer() else num_val
    u = unit_str.lower()
    if u.startswith("h"):
        return f"{n} Hour" if n == 1 else f"{n} Hours"
    if u.startswith("d"):
        return f"{n} Day" if n == 1 else f"{n} Days"
    if u.startswith("w"):
        return f"{n} Week" if n == 1 else f"{n} Weeks"
    if u.startswith("m"):
        return f"{n} Month" if n == 1 else f"{n} Months"
    if u.startswith("y"):
        return f"{n} Year" if n == 1 else f"{n} Years"
    return f"{n} {unit_str}"


def _canonical_panel_folder(raw_panel: str, raw_name: str = "", raw_duration: str = "") -> Tuple[str, str]:
    panel = (raw_panel or "").strip()
    name = (raw_name or "").strip()
    dur = (raw_duration or "").strip()

    combined = panel if panel else name
    if not combined:
        combined = "Panel"

    extracted_durations: List[str] = []
    for match in _DURATION_TOKEN_RE.finditer(f"{panel} {name} {dur}"):
        extracted_durations.append(_normalize_duration_label(match.group(1), match.group(2)))

    folder = _DURATION_TOKEN_RE.sub(" ", combined)
    folder = re.sub(r"\b(key|keys|pass|plan|package|validity|duration|vip|mod|panel)\b", " ", folder, flags=re.IGNORECASE)
    folder = re.sub(r"[-–|•:/]+", " ", folder)
    folder = re.sub(r"\s+", " ", folder).strip(" -–|•:/()[]{}")

    compact_key = re.sub(r"[^a-z0-9]", "", folder.lower())
    if compact_key in ("mhack", "mhackpanel", "mhackmod", "mhackcheat"):
        folder = "M-HACK"
    elif not folder:
        folder = panel or name or "Panel"

    if dur and not re.fullmatch(r"(lifetime|permanent|unlimited)", dur.strip(), re.IGNORECASE):
        m_dur = _DURATION_TOKEN_RE.search(dur)
        clean_dur = _normalize_duration_label(m_dur.group(1), m_dur.group(2)) if m_dur else dur.strip()
    elif extracted_durations:
        clean_dur = extracted_durations[0]
    else:
        clean_dur = dur.strip() or "Lifetime"

    return folder, clean_dur


def _duration_sort_key(duration_str: str) -> Tuple[int, float]:
    s = (duration_str or "").strip().lower()
    if s in ("lifetime", "permanent", "unlimited"):
        return (2, 999999.0)
    m = _DURATION_TOKEN_RE.search(s)
    if not m:
        return (1, 999999.0)
    val = float(m.group(1))
    unit = m.group(2).lower()
    if unit.startswith("h"):
        hours = val
    elif unit.startswith("d"):
        hours = val * 24
    elif unit.startswith("w"):
        hours = val * 24 * 7
    elif unit.startswith("m"):
        hours = val * 24 * 30
    elif unit.startswith("y"):
        hours = val * 24 * 365
    else:
        hours = val * 24
    return (0, hours)


def save_all_data_snapshot() -> Tuple[str, str, Dict[str, int]]:
    os.makedirs(BACKUP_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    db_backup_path = os.path.join(BACKUP_DIR, f"backup_{stamp}.db")
    json_backup_path = os.path.join(BACKUP_DIR, f"all_data_{stamp}.json")

    conn = _connect_db()
    conn.row_factory = sqlite3.Row
    try:
        backup_conn = sqlite3.connect(db_backup_path)
        conn.backup(backup_conn)
        backup_conn.close()

        tables = [
            "users", "products", "product_keys", "orders",
            "tickets", "settings", "coupons", "redeemed",
            "transactions", "crypto_txns", "pending_usd_deposits",
            "spin_rewards", "activity_logs", "referral_commissions"
        ]
        export_payload: Dict[str, Any] = {
            "exported_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "tables": {}
        }
        counts: Dict[str, int] = {}
        c = conn.cursor()
        for t in tables:
            try:
                rows = c.execute(f"SELECT * FROM {t}").fetchall()
                export_payload["tables"][t] = [dict(r) for r in rows]
                counts[t] = len(rows)
            except sqlite3.OperationalError:
                export_payload["tables"][t] = []
                counts[t] = 0
    finally:
        conn.close()

    with open(json_backup_path, "w", encoding="utf-8") as f:
        json.dump(export_payload, f, indent=2, ensure_ascii=False)

    return db_backup_path, json_backup_path, counts


def _merge_payload_into_db(conn: sqlite3.Connection, payload: Dict[str, Any]) -> Dict[str, int]:
    c = conn.cursor()
    tables_data = payload.get("tables") if isinstance(payload, dict) and isinstance(payload.get("tables"), dict) else payload
    if not isinstance(tables_data, dict):
        raise ValueError("Invalid backup JSON format.")

    stats = {
        "users_added": 0,
        "users_merged": 0,
        "orders_imported": 0,
        "transactions_imported": 0,
        "products_imported": 0,
        "keys_imported": 0,
        "coupons_imported": 0,
        "settings_imported": 0,
    }

    for u in tables_data.get("users", []) or []:
        if not isinstance(u, dict) or u.get("user_id") is None:
            continue
        uid = safe_int(u.get("user_id"))
        if uid <= 0:
            continue
        bal = safe_float(u.get("balance"), 0.0)
        spent = safe_float(u.get("spent"), 0.0)
        orders_cnt = safe_int(u.get("orders_count"), 0)
        saved = safe_float(u.get("total_saved"), 0.0)
        is_res = 1 if safe_int(u.get("is_reseller"), 0) else 0
        is_ban = 1 if safe_int(u.get("is_banned"), 0) else 0
        warns = safe_int(u.get("warnings"), 0)
        lang = str(u.get("language") or "en")
        ref_by = u.get("referred_by")
        ref_cnt = safe_int(u.get("referrals_count"), 0)
        ref_earn = safe_float(u.get("referral_earnings"), 0.0)

        existing = c.execute(
            "SELECT balance, spent, orders_count, total_saved, is_reseller, phone, first_name, username FROM users WHERE user_id=?",
            (uid,)
        ).fetchone()

        if existing:
            new_bal = safe_float(existing[0], 0.0) + bal
            new_spent = safe_float(existing[1], 0.0) + spent
            new_orders = safe_int(existing[2], 0) + orders_cnt
            new_saved = safe_float(existing[3], 0.0) + saved
            new_res = 1 if (existing[4] or is_res) else 0
            phone = existing[5] or u.get("phone")
            fname = u.get("first_name") or existing[6] or "User"
            uname = u.get("username") or existing[7] or ""
            acc_type = "Reseller" if new_res else (u.get("account_type") or "Regular")

            c.execute(
                "UPDATE users SET phone=?, first_name=?, username=?, balance=?, account_type=?, "
                "orders_count=?, spent=?, is_reseller=?, reseller_since=COALESCE(reseller_since, ?), "
                "total_saved=?, is_banned=?, warnings=?, language=? "
                "WHERE user_id=?",
                (
                    phone, fname, uname, new_bal, acc_type, new_orders, new_spent,
                    new_res, u.get("reseller_since"), new_saved, is_ban, warns,
                    lang, uid
                )
            )
            stats["users_merged"] += 1
        else:
            c.execute(
                "INSERT OR IGNORE INTO users (user_id, phone, first_name, username, balance, account_type, "
                "orders_count, spent, last_spin, joined_date, is_reseller, reseller_since, total_saved, "
                "is_banned, warnings, language, referred_by, referrals_count, referral_earnings) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    uid, u.get("phone"), u.get("first_name") or "User", u.get("username") or "",
                    bal, u.get("account_type") or ("Reseller" if is_res else "Regular"),
                    orders_cnt, spent, u.get("last_spin"),
                    u.get("joined_date") or datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    is_res, u.get("reseller_since"), saved, is_ban, warns,
                    lang, ref_by, ref_cnt, ref_earn
                )
            )
            stats["users_added"] += 1

    old_to_new_prod_id: Dict[int, int] = {}
    for p in tables_data.get("products", []) or []:
        if not isinstance(p, dict) or not p.get("name"):
            continue
        old_pid = safe_int(p.get("id"), 0)
        cat = str(p.get("category") or "ANDROID NON ROOT PANEL")
        panel_name = str(p.get("panel_name") or "")
        name = str(p.get("name") or "")
        price_inr = safe_float(p.get("price_inr"), 0.0)
        reseller_price = safe_float(p.get("reseller_price"), 0.0)
        stock = safe_int(p.get("stock"), 0)
        apk_link = str(p.get("apk_link") or "")
        validity = str(p.get("validity") or "Lifetime")
        device_limit = str(p.get("device_limit") or "1 Device")
        is_active = 1 if safe_int(p.get("is_active"), 1) else 0
        product_pid = str(p.get("product_pid") or "")
        duration_string = str(p.get("duration_string") or "")
        key_type = str(p.get("key_type") or "V2")

        found = c.execute(
            "SELECT id FROM products WHERE category=? AND panel_name=? AND name=?",
            (cat, panel_name, name)
        ).fetchone()
        if found:
            target_pid = safe_int(found[0])
        else:
            c.execute(
                "INSERT INTO products (category, panel_name, name, price_inr, reseller_price, stock, "
                "apk_link, validity, device_limit, is_active, product_pid, duration_string, key_type) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    cat, panel_name, name, price_inr, reseller_price, stock,
                    apk_link, validity, device_limit, is_active, product_pid, duration_string, key_type
                )
            )
            target_pid = safe_int(c.lastrowid)
            stats["products_imported"] += 1
        if old_pid:
            old_to_new_prod_id[old_pid] = target_pid

    for k in tables_data.get("product_keys", []) or []:
        if not isinstance(k, dict) or not k.get("key_text"):
            continue
        raw_pid = safe_int(k.get("product_id"), 0)
        target_pid = old_to_new_prod_id.get(raw_pid, raw_pid)
        if not target_pid:
            continue
        key_text = str(k.get("key_text")).strip()
        is_used = 1 if safe_int(k.get("is_used"), 0) else 0
        exists = c.execute(
            "SELECT id FROM product_keys WHERE product_id=? AND key_text=?",
            (target_pid, key_text)
        ).fetchone()
        if not exists:
            c.execute(
                "INSERT INTO product_keys (product_id, key_text, is_used) VALUES (?, ?, ?)",
                (target_pid, key_text, is_used)
            )
            stats["keys_imported"] += 1

    for target_pid in set(old_to_new_prod_id.values()):
        unused_cnt = c.execute(
            "SELECT COUNT(*) FROM product_keys WHERE product_id=? AND is_used=0",
            (target_pid,)
        ).fetchone()[0]
        c.execute("UPDATE products SET stock=? WHERE id=?", (unused_cnt, target_pid))

    for o in tables_data.get("orders", []) or []:
        if not isinstance(o, dict) or o.get("user_id") is None:
            continue
        uid = safe_int(o.get("user_id"))
        pname = str(o.get("product_name") or "")
        paid = safe_float(o.get("price_paid"), 0.0)
        dkey = str(o.get("delivered_key") or "")
        pdate = str(o.get("purchase_date") or "")
        src = str(o.get("source") or "LOCAL")
        aoid = str(o.get("api_order_id") or "")

        dup = c.execute(
            "SELECT id FROM orders WHERE user_id=? AND product_name=? AND delivered_key=? AND purchase_date=?",
            (uid, pname, dkey, pdate)
        ).fetchone()
        if not dup:
            c.execute(
                "INSERT INTO orders (user_id, product_name, price_paid, delivered_key, purchase_date, source, api_order_id) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (uid, pname, paid, dkey, pdate, src, aoid)
            )
            stats["orders_imported"] += 1

    for t in tables_data.get("transactions", []) or []:
        if not isinstance(t, dict) or not t.get("order_id"):
            continue
        oid = str(t.get("order_id"))
        uid = safe_int(t.get("user_id"))
        amt = safe_float(t.get("amount_inr"), 0.0)
        st = str(t.get("status") or "paid")
        ts = safe_int(t.get("timestamp"), int(time.time()))
        qr = str(t.get("qr_url") or "")
        upi = str(t.get("upi_id") or "")
        exp = safe_int(t.get("expires_at"), ts)

        ex = c.execute("SELECT order_id FROM transactions WHERE order_id=?", (oid,)).fetchone()
        if not ex:
            c.execute(
                "INSERT INTO transactions (order_id, user_id, amount_inr, status, timestamp, qr_url, upi_id, expires_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (oid, uid, amt, st, ts, qr, upi, exp)
            )
            stats["transactions_imported"] += 1

    for cp in tables_data.get("coupons", []) or []:
        if isinstance(cp, dict) and cp.get("code"):
            c.execute(
                "INSERT OR IGNORE INTO coupons (code, amount, uses_left) VALUES (?, ?, ?)",
                (str(cp["code"]).upper(), safe_float(cp.get("amount"), 0.0), safe_int(cp.get("uses_left"), 0))
            )
            stats["coupons_imported"] += 1

    for rd in tables_data.get("redeemed", []) or []:
        if isinstance(rd, dict) and rd.get("user_id") and rd.get("code"):
            uid = safe_int(rd["user_id"])
            code = str(rd["code"]).upper()
            if not c.execute("SELECT 1 FROM redeemed WHERE user_id=? AND code=?", (uid, code)).fetchone():
                c.execute("INSERT INTO redeemed (user_id, code) VALUES (?, ?)", (uid, code))

    for st_row in tables_data.get("settings", []) or []:
        if isinstance(st_row, dict) and st_row.get("key") and st_row.get("value") is not None:
            k = str(st_row["key"])
            if k in ("migration_done",):
                continue
            c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, str(st_row["value"])))
            stats["settings_imported"] += 1

    return stats


def restore_from_uploaded_file(local_path: str, filename: str) -> Dict[str, Any]:
    os.makedirs(BACKUP_DIR, exist_ok=True)
    pre_stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    if os.path.exists(DB_FILE):
        shutil.copy2(DB_FILE, os.path.join(BACKUP_DIR, f"pre_restore_{pre_stamp}.db"))

    lower_name = (filename or "").lower()
    if lower_name.endswith(".json"):
        with open(local_path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        conn = _connect_db()
        try:
            stats = _merge_payload_into_db(conn, payload)
            conn.commit()
            _SETTINGS_CACHE.clear()
            _USER_META_CACHE.clear()
            return {"mode": "JSON_MERGE", "stats": stats}
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    conn_src = sqlite3.connect(local_path)
    conn_src.row_factory = sqlite3.Row
    try:
        tables = [
            "users", "products", "product_keys", "orders",
            "tickets", "settings", "coupons", "redeemed",
            "transactions", "crypto_txns", "pending_usd_deposits"
        ]
        payload = {"tables": {}}
        for t in tables:
            try:
                rows = conn_src.execute(f"SELECT * FROM {t}").fetchall()
                payload["tables"][t] = [dict(r) for r in rows]
            except sqlite3.OperationalError:
                payload["tables"][t] = []
    finally:
        conn_src.close()

    conn_dst = _connect_db()
    try:
        stats = _merge_payload_into_db(conn_dst, payload)
        conn_dst.commit()
        _SETTINGS_CACHE.clear()
        _USER_META_CACHE.clear()
        return {"mode": "DB_MERGE", "stats": stats}
    except Exception:
        conn_dst.rollback()
        raise
    finally:
        conn_dst.close()


# ==============================================================================
# 3. STRING RESOURCES & EMOJI RENDERER
# ==============================================================================
UI_TEXTS = {
    "start_menu": TRANSLATIONS["en"]["start_menu"],
    "add_balance_menu": TRANSLATIONS["en"]["add_balance_menu"],
}


def apply_emojis(template: str) -> str:
    emoji_map = {
        '{store_title}': get_emoji('store_title'),
        '{product_store}': get_emoji('product_store'),
        '{profile}': get_emoji('profile'),
        '{add_balance}': get_emoji('add_balance'),
        '{history}': get_emoji('history'),
        '{tutorial}': get_emoji('tutorial'),
        '{support}': get_emoji('support'),
        '{telegram}': get_emoji('telegram'),
        '{whatsapp}': get_emoji('whatsapp'),
        '{upi}': get_emoji('upi'),
        '{language}': get_emoji('language'),
        '{lucky_draw}': get_emoji('lucky_draw'),
        '{referral}': get_emoji('referral'),
        '{info_icon}': get_emoji('info_icon'),
        '{check_icon}': get_emoji('check_icon'),
        '{checkbox_icon}': get_emoji('checkbox_icon'),
        '{shield_icon}': get_emoji('shield_icon'),
        '{money_icon}': get_emoji('money_icon'),
        '{redeem_icon}': get_emoji('redeem_icon'),
        '{wallet_left}': get_emoji('wallet_left'),
        '{wallet_right}': get_emoji('wallet_right'),
        '{point_down}': get_emoji('point_down'),
    }
    for placeholder, emoji_tag in emoji_map.items():
        template = template.replace(placeholder, emoji_tag)
    return template


def get_ui_text(key: str, lang: str = "en", **kwargs) -> str:
    custom = get_setting(f"ui_{key}", "")
    if custom:
        template = custom
    else:
        lang_pack = TRANSLATIONS.get(lang, TRANSLATIONS["en"])
        template = lang_pack.get(key) or TRANSLATIONS["en"].get(key) or UI_TEXTS.get(key, "")
    template = apply_emojis(template)
    if kwargs:
        try:
            return template.format(**kwargs)
        except KeyError as e:
            logger.warning(f"Missing formatting key for template {key}: {e}")
    return template


# ==============================================================================
# 4. DATABASE INITIALISATION & MIGRATION
# ==============================================================================
def init_db() -> None:
    conn = _connect_db()
    c = conn.cursor()

    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            phone TEXT,
            first_name TEXT,
            username TEXT,
            balance REAL DEFAULT 0.0,
            account_type TEXT DEFAULT 'Regular',
            orders_count INTEGER DEFAULT 0,
            spent REAL DEFAULT 0.0,
            last_spin TEXT,
            spins_today INTEGER DEFAULT 0,
            joined_date TEXT,
            is_reseller INTEGER DEFAULT 0,
            reseller_since TEXT,
            total_saved REAL DEFAULT 0.0,
            is_banned INTEGER DEFAULT 0,
            warnings INTEGER DEFAULT 0,
            language TEXT DEFAULT 'en',
            referred_by INTEGER,
            referrals_count INTEGER DEFAULT 0,
            referral_earnings REAL DEFAULT 0.0
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT,
            panel_name TEXT DEFAULT '',
            name TEXT,
            price_inr REAL,
            reseller_price REAL DEFAULT 0.0,
            stock INTEGER,
            apk_link TEXT,
            validity TEXT DEFAULT 'Lifetime',
            device_limit TEXT DEFAULT '1 Device',
            is_active INTEGER DEFAULT 1,
            product_pid TEXT DEFAULT '',
            duration_string TEXT DEFAULT '',
            key_type TEXT DEFAULT 'V2'
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS product_keys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER,
            key_text TEXT,
            is_used INTEGER DEFAULT 0
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            product_name TEXT,
            price_paid REAL,
            delivered_key TEXT,
            purchase_date TEXT,
            source TEXT DEFAULT 'LOCAL',
            api_order_id TEXT DEFAULT ''
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            message TEXT,
            status TEXT DEFAULT 'Open',
            created_at TEXT
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS coupons (
            code TEXT PRIMARY KEY,
            amount REAL,
            uses_left INTEGER
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS redeemed (
            user_id INTEGER,
            code TEXT
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            order_id TEXT PRIMARY KEY,
            user_id INTEGER,
            amount_inr REAL,
            status TEXT,
            timestamp INTEGER,
            qr_url TEXT,
            upi_id TEXT,
            expires_at INTEGER
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS crypto_txns (
            txid TEXT PRIMARY KEY,
            user_id INTEGER,
            amount_usdt REAL,
            timestamp INTEGER
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS pending_usd_deposits (
            req_id TEXT PRIMARY KEY,
            user_id INTEGER,
            amount_usd REAL,
            inr_equiv REAL,
            usd_rate REAL,
            photo_file_id TEXT,
            transfer_id TEXT,
            status TEXT DEFAULT 'pending',
            created_at TEXT
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS spin_rewards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount REAL
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT,
            details TEXT,
            timestamp TEXT
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS referral_commissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            referrer_id INTEGER,
            buyer_id INTEGER,
            order_id INTEGER UNIQUE,
            purchase_amount REAL,
            commission_rate REAL,
            commission_amount REAL,
            level INTEGER DEFAULT 1,
            created_at TEXT
        )
    ''')

    migrations = [
        "ALTER TABLE users ADD COLUMN language TEXT DEFAULT 'en'",
        "ALTER TABLE users ADD COLUMN spins_today INTEGER DEFAULT 0",
        "ALTER TABLE users ADD COLUMN referred_by INTEGER",
        "ALTER TABLE users ADD COLUMN referrals_count INTEGER DEFAULT 0",
        "ALTER TABLE users ADD COLUMN referral_earnings REAL DEFAULT 0.0",
        "ALTER TABLE products ADD COLUMN is_active INTEGER DEFAULT 1",
        "ALTER TABLE tickets ADD COLUMN created_at TEXT",
        "ALTER TABLE users ADD COLUMN is_banned INTEGER DEFAULT 0",
        "ALTER TABLE users ADD COLUMN warnings INTEGER DEFAULT 0",
        "ALTER TABLE products ADD COLUMN panel_name TEXT DEFAULT ''",
        "ALTER TABLE transactions ADD COLUMN qr_url TEXT",
        "ALTER TABLE transactions ADD COLUMN upi_id TEXT",
        "ALTER TABLE transactions ADD COLUMN expires_at INTEGER",
        "ALTER TABLE products ADD COLUMN product_pid TEXT DEFAULT ''",
        "ALTER TABLE products ADD COLUMN duration_string TEXT DEFAULT ''",
        "ALTER TABLE products ADD COLUMN key_type TEXT DEFAULT 'V2'",
        "ALTER TABLE orders ADD COLUMN source TEXT DEFAULT 'LOCAL'",
        "ALTER TABLE orders ADD COLUMN api_order_id TEXT DEFAULT ''"
    ]
    for mig in migrations:
        try:
            c.execute(mig)
        except sqlite3.OperationalError:
            pass

    c.execute("CREATE INDEX IF NOT EXISTS idx_products_active_panel ON products(is_active, panel_name)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_product_keys_prod_used ON product_keys(product_id, is_used)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_users_referred_by ON users(referred_by)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_transactions_status ON transactions(status)")

    default_settings = [
        ('reseller_system_status', 'ON'),
        ('bot_status', 'ON'),
        ('how_to_video', 'None'),
        ('sgvip_token', SGVIP_API_TOKEN),
        ('usd_rate', str(DEFAULT_USDT_TO_INR)),
        ('binance_id', ''),
        ('binance_api', ''),
        ('binance_secret', ''),
        ('binance_address', ''),
        ('lucky_draw_status', 'ON'),
        ('daily_spin_limit', '1'),
        ('referral_status', 'ON'),
        ('referral_bonus', '5.0'),
        ('referral_commission_rate', '5.0'),
        ('referral_commission_status', 'ON'),
        ('reseller_setup_fee', '200.0'),
        ('reseller_min_balance', '500.0'),
        ('migration_done', '0'),
        ('support_telegram', 'https://t.me/YourSupport'),
        ('support_whatsapp', 'https://wa.me/YourNumber'),
        ('reseller_api_url', RESELLER_API_URL),
        ('reseller_api_key', RESELLER_API_KEY),
        ('reseller_master_key', RESELLER_MASTER_KEY),
        ('reseller_user_agent', RESELLER_USER_AGENT),
        ('reseller_api_status', 'ON'),
    ]
    for slot, emoji_id in DEFAULT_EMOJIS.items():
        default_settings.append((f"emoji_{slot}", emoji_id))

    for key, val in default_settings:
        c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, val))

    reward_count = c.execute("SELECT COUNT(*) FROM spin_rewards").fetchone()[0]
    if reward_count == 0:
        for amt in [1.0, 2.0, 3.0, 5.0, 10.0, 15.0, 25.0]:
            c.execute("INSERT INTO spin_rewards (amount) VALUES (?)", (amt,))

    conn.commit()
    conn.close()


def migrate_categories() -> None:
    done = get_setting("migration_done", "0")
    conn = _connect_db()
    c = conn.cursor()
    for slot, emoji_id in DEFAULT_EMOJIS.items():
        c.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
            (f"emoji_{slot}", emoji_id)
        )
    conn.commit()
    products = c.execute("SELECT id, price_inr, reseller_price FROM products").fetchall()
    for prod in products:
        pid = prod[0]
        p_val = safe_float(prod[1], 0.0)
        r_val = safe_float(prod[2], 0.0)
        c.execute("UPDATE products SET price_inr=?, reseller_price=? WHERE id=?", (p_val, r_val, pid))
    conn.commit()
    conn.close()

    if done == "1":
        return

    mapping = {
        "android non root panel": "ANDROID NON ROOT PANEL",
        "android root panel": "ANDROID ROOT PANEL",
        "pc panel": "PC PANEL",
        "ios panel": "IOS PANEL",
        "other": "OTHER",
    }
    for old, new in mapping.items():
        db_query("UPDATE products SET category = ? WHERE LOWER(category) = ?", (new, old))

    db_query(
        "UPDATE products SET category = 'OTHER' WHERE LOWER(category) NOT IN (?, ?, ?, ?, ?)",
        ("android non root panel", "android root panel", "pc panel", "ios panel", "other")
    )
    set_setting("migration_done", "1")


# ==============================================================================
# 5. MIDDLEWARES & SECURITY
# ==============================================================================
class GlobalSecurityMiddleware(BaseMiddleware):
    def __init__(self):
        super().__init__()
        self.last_action_times: Dict[int, float] = {}

    async def __call__(self, handler, event, data):
        from_user = getattr(event, "from_user", None)
        if not from_user:
            return await handler(event, data)
        user_id = from_user.id
        now = time.monotonic()
        if user_id in self.last_action_times and (now - self.last_action_times[user_id]) < 0.15:
            return
        self.last_action_times[user_id] = now

        if user_id != ADMIN_ID:
            meta = get_user_meta(user_id)
            if meta["is_banned"]:
                msg = f"{get_emoji('shield_icon')} <b>ACCESS DENIED</b>\nYou have been banned from using this bot."
                if isinstance(event, Message):
                    await event.answer(msg)
                elif isinstance(event, CallbackQuery):
                    await event.answer("ACCESS DENIED", show_alert=True)
                return

            status = get_setting("bot_status", "ON")
            if status == 'OFF':
                msg = f"{get_emoji('info_icon')} <b>Store Maintenance</b>\n\nThe store is currently offline for updates."
                if isinstance(event, Message):
                    await event.answer(msg)
                elif isinstance(event, CallbackQuery):
                    await event.answer("Bot is currently OFF for Maintenance.", show_alert=True)
                return

        return await handler(event, data)


dp.message.middleware(GlobalSecurityMiddleware())
dp.callback_query.middleware(GlobalSecurityMiddleware())


# ==============================================================================
# 6. FSM STATES
# ==============================================================================
class UserStates(StatesGroup):
    wait_for_ticket = State()
    wait_for_redeem = State()
    wait_for_crypto_txid = State()
    custom_amount_input = State()
    custom_usd_input = State()
    wait_for_usd_screenshot = State()
    wait_for_usd_transfer_id = State()
    wait_for_android_id = State()


class AdminStates(StatesGroup):
    add_prod_category = State()
    add_prod_panel_name = State()
    add_prod_name = State()
    add_prod_validity = State()
    add_prod_device_limit = State()
    add_prod_price = State()
    add_prod_reseller_price = State()
    add_prod_apk = State()
    add_prod_pid = State()
    add_prod_duration = State()
    add_prod_key_type = State()
    add_prod_keys = State()

    edit_prod_field = State()
    wait_for_new_value = State()
    wait_for_add_keys = State()
    wait_for_delete_key = State()

    broadcast_msg = State()
    add_coupon_code = State()
    add_coupon_amount = State()
    add_coupon_uses = State()

    wait_for_sgvip_token = State()
    wait_for_usd_rate = State()
    wait_for_binance_id = State()
    wait_for_binance_api = State()
    wait_for_binance_secret = State()
    wait_for_binance_address = State()

    ticket_reply_msg = State()
    reseller_manage_id = State()
    manage_target_user = State()
    wait_for_add_money = State()
    wait_for_minus_money = State()
    wait_for_warning = State()

    wait_for_howto_video = State()
    edit_ui_text = State()
    edit_reseller_price = State()
    wait_for_reseller_setup_fee = State()
    wait_for_reseller_min_balance = State()
    confirm_ban = State()

    wait_for_support_telegram = State()
    wait_for_support_whatsapp = State()
    wait_for_category_emoji = State()
    wait_for_panel_emoji_id = State()
    wait_for_emoji_slot = State()

    wait_for_reseller_url = State()
    wait_for_reseller_api_key = State()
    wait_for_reseller_master_key = State()
    wait_for_reseller_user_agent = State()

    wait_for_restore_file = State()
    wait_for_referral_bonus = State()
    wait_for_referral_comm_rate = State()
    wait_for_spin_rewards = State()
    wait_for_spin_limit = State()


# ==============================================================================
# 7. KEYBOARDS & TELEGRAM PREMIUM EMOJI HELPERS
# ==============================================================================
def get_category_emoji(category: str) -> str:
    custom = get_setting(f"cat_emoji_{category}", "")
    if custom and custom.isdigit():
        return custom
    slot_map = {
        "ANDROID NON ROOT PANEL": "category_android_non_root",
        "ANDROID ROOT PANEL": "category_android_root",
        "PC PANEL": "category_pc",
        "IOS PANEL": "category_ios",
        "OTHER": "category_other",
    }
    slot = slot_map.get(category)
    return get_emoji_icon(slot, DEFAULT_EMOJIS.get(slot, "")) if slot else ""


def get_panel_emoji(panel_name: str) -> str:
    stored = get_setting(f"panel_emoji_{panel_name}", "")
    if stored and stored.isdigit():
        return stored
    return get_emoji_icon("product_store")


def main_menu_kb(user_id: Optional[int] = None, lang: str = "en") -> InlineKeyboardMarkup:
    sys_status = get_setting("reseller_system_status", "ON")
    lucky_status = get_setting("lucky_draw_status", "ON")
    refer_status = get_setting("referral_status", "ON")

    is_reseller = bool(user_id and get_user_meta(user_id)["is_reseller"])

    rows = [
        [btn(tr('btn_shop', lang), callback_data="menu_shop")],
        [
            btn(tr('btn_profile', lang), callback_data="menu_profile"),
            btn(tr('btn_add_balance', lang), callback_data="menu_add_balance"),
        ],
        [
            btn(tr('btn_tutorials', lang), callback_data="menu_how_to"),
            btn(tr('btn_support', lang), callback_data="menu_support"),
        ],
    ]

    if sys_status == 'ON' or is_reseller:
        rows.append([btn(tr('btn_reseller', lang), callback_data="menu_reseller_dash")])

    extra_row = []
    if refer_status == "ON":
        extra_row.append(btn(tr('btn_refer', lang), callback_data="menu_refer"))
    if lucky_status == "ON":
        extra_row.append(btn(tr('btn_lucky_draw', lang), callback_data="menu_lucky_draw"))
    if extra_row:
        rows.append(extra_row)

    rows.append([btn(tr('btn_language', lang), callback_data="menu_language")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def back_kb(callback: str = "back_main", lang: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[btn(tr('btn_back', lang), callback_data=callback)]])


def language_kb(current_lang: str = "en") -> InlineKeyboardMarkup:
    rows: List[List[InlineKeyboardButton]] = []
    items = list(SUPPORTED_LANGUAGES.items())
    for i in range(0, len(items), 2):
        row = []
        for code, label in items[i:i + 2]:
            active_mark = " (Active)" if code == current_lang else ""
            row.append(btn(f"{label}{active_mark}", callback_data=f"set_lang_{code}"))
        rows.append(row)
    rows.append([btn(tr('btn_back', current_lang), callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_kb() -> InlineKeyboardMarkup:
    status_val = get_setting("bot_status", "ON")
    lucky_val = get_setting("lucky_draw_status", "ON")
    refer_val = get_setting("referral_status", "ON")
    comm_rate = get_setting("referral_commission_rate", "5.0")
    rate_val = get_usd_rate()
    bin_id = get_binance_id()
    bin_short = bin_id if len(bin_id) <= 14 else (bin_id[:12] + "..")

    rows = [
        [btn("Bot Statistics", callback_data="admin_view_stats")],
        [btn("User Control Panel", callback_data="admin_user_control_start")],
        [
            btn("Add Product", callback_data="admin_add_prod"),
            btn("Manage Products", callback_data="admin_manage_prods"),
        ],
        [
            btn("Bulk Add Keys", callback_data="admin_bulk_keys"),
            btn("Save All Data", callback_data="admin_save_all_data"),
        ],
        [
            btn("Restore Data", callback_data="admin_restore_data"),
            btn(f"USD Rate (₹{rate_val:.2f})", callback_data="admin_edit_usd_rate"),
        ],
        [
            btn(f"Binance: {bin_short}", callback_data="admin_set_binance_id"),
            btn("Reseller API Settings", callback_data="admin_reseller_api"),
        ],
        [
            btn("Lucky Draw Settings", callback_data="admin_lucky_draw_menu"),
            btn(f"Referral ({comm_rate}%)", callback_data="admin_referral_menu"),
        ],
        [
            btn("Reseller Mgmt", callback_data="admin_reseller_menu"),
            btn("Create Coupon", callback_data="admin_create_coupon"),
        ],
        [
            btn("Broadcast", callback_data="admin_broadcast_btn"),
            btn("View Tickets", callback_data="admin_view_tickets"),
        ],
        [
            btn("Tutorial Video", callback_data="admin_set_video"),
            btn("Edit All Emojis", callback_data="admin_edit_emojis"),
        ],
        [
            btn("Payment Gateway Setup", callback_data="admin_setup_sgvip"),
            btn("Edit UI Texts", callback_data="admin_edit_ui_menu"),
        ],
        [
            btn("Edit Reseller Price", callback_data="admin_edit_reseller_price"),
            btn("Reseller Fee", callback_data="admin_set_reseller_fee"),
        ],
        [
            btn("Min Balance", callback_data="admin_set_reseller_min"),
            btn("Set Support Links", callback_data="admin_set_support_links"),
        ],
        [
            btn("Set Category Emojis", callback_data="admin_set_category_emojis"),
            btn("Set Panel Emojis", callback_data="admin_set_panel_emojis"),
        ],
        [
            btn(f"Lucky Draw: {lucky_val}", callback_data="admin_toggle_lucky_sys"),
            btn(f"Referral: {refer_val}", callback_data="admin_toggle_refer_sys"),
        ],
        [
            btn(f"Bot Status: {status_val}", callback_data="admin_toggle_bot"),
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_back_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[btn("Back to Admin", callback_data="admin_panel_back")]])


# ==============================================================================
# 8. NOTIFICATIONS & 2-TIER FULFILLMENT ENGINE + AUTO CATALOG SYNC + REF COMM
# ==============================================================================
async def send_advanced_notification(
    user_id: int,
    notif_type: str,
    amount: float,
    product: Optional[str] = None,
    key: Optional[str] = None,
    gateway: str = "SGVIP"
) -> None:
    user_info = db_query("SELECT first_name, phone, username, is_reseller FROM users WHERE user_id=?", (user_id,), fetchone=True, commit=False)
    name = user_info[0] if user_info else "Unknown"
    phone = user_info[1] if user_info and user_info[1] else "Not Provided"
    username = f"@{user_info[2]}" if user_info and user_info[2] else "None"

    tag_str = f"{get_emoji('reseller')} Reseller" if (user_info and user_info[3]) else f"{get_emoji('regular_user')} Regular"
    time_now = datetime.now().strftime("%d-%m-%Y %I:%M %p")

    if notif_type == "ORDER":
        title = f"{get_emoji('product_store')} <b>NEW ORDER PROCESSED!</b> {get_emoji('check_icon')}"
        details = (
            f"{get_emoji('history')} <b>Product:</b> {html.escape(str(product))}\n"
            f"{get_emoji('redeem_icon')} <b>Key:</b> <code>{html.escape(str(key))}</code>\n"
            f"{get_emoji('money_icon')} <b>Amount Paid:</b> ₹{amount:.2f}\n"
            f"{get_emoji('joined_grid')} <b>Time:</b> {time_now}"
        )
    else:
        title = f"{get_emoji('wallet')} <b>NEW WALLET DEPOSIT!</b> {get_emoji('check_icon')}"
        details = (
            f"{get_emoji('money_icon')} <b>Amount Added:</b> ₹{amount:.2f}\n"
            f"{get_emoji('upi')} <b>Gateway:</b> {html.escape(gateway)}\n"
            f"{get_emoji('grid_id')} <b>Reference:</b> <code>{html.escape(str(product))}</code>\n"
            f"{get_emoji('joined_grid')} <b>Time:</b> {time_now}"
        )

    msg = (
        f"{title}\n━━━━━━━━━━━━━━━━━━\n"
        f"{get_emoji('name')} <b>Name:</b> {html.escape(str(name))}\n"
        f"{get_emoji('grid_id')} <b>User ID:</b> <code>{user_id}</code>\n"
        f"{get_emoji('whatsapp')} <b>Phone:</b> {html.escape(str(phone))}\n"
        f"{get_emoji('telegram')} <b>Username:</b> {html.escape(username)}\n"
        f"{get_emoji('account_level')} <b>Status:</b> {tag_str}\n"
        f"━━━━━━━━━━━━━━━━━━\n{details}"
    )
    try:
        await bot.send_message(ADMIN_ID, msg, parse_mode='HTML')
    except Exception as e:
        logger.error(f"Failed to send admin notification: {e}")


def _normalize_panel_base_url(raw_url: Optional[str]) -> str:
    url = (raw_url or RESELLER_API_URL).strip().rstrip("/")
    for suffix in ("/api/v1/generate", "/api/v1/catalog", "/api/v1/balance"):
        if url.lower().endswith(suffix):
            url = url[:-len(suffix)].rstrip("/")
            break
    return url


def get_reseller_config() -> Dict[str, str]:
    api_key = get_setting("reseller_api_key", RESELLER_API_KEY).strip()
    if api_key == "YOUR_RESELLER_API_KEY":
        api_key = RESELLER_API_KEY
    return {
        "url": _normalize_panel_base_url(get_setting("reseller_api_url", RESELLER_API_URL)),
        "api_key": api_key,
        "master_key": get_setting("reseller_master_key", RESELLER_MASTER_KEY),
        "user_agent": get_setting("reseller_user_agent", RESELLER_USER_AGENT),
        "status": get_setting("reseller_api_status", "ON"),
    }


def is_reseller_api_enabled() -> bool:
    return get_reseller_config().get("status", "ON").upper() == "ON"


def product_api_ready(product_pid: Optional[str], duration_string: Optional[str] = None) -> bool:
    if not is_reseller_api_enabled():
        return False
    pid = (product_pid or "").strip()
    return bool(pid) and pid.lower() not in ("none", "null", "0")


def take_local_keys(prod_id: int, quantity: int) -> List[Tuple[int, str]]:
    if quantity <= 0:
        return []
    conn = _connect_db()
    try:
        c = conn.cursor()
        rows = c.execute(
            "SELECT id, key_text FROM product_keys WHERE product_id=? AND is_used=0 ORDER BY id LIMIT ?",
            (prod_id, quantity)
        ).fetchall()
        if not rows:
            conn.rollback()
            return []
        ids = [(r[0],) for r in rows]
        c.executemany("UPDATE product_keys SET is_used=1 WHERE id=?", ids)
        c.execute("UPDATE products SET stock = MAX(stock - ?, 0) WHERE id=?", (len(rows), prod_id))
        conn.commit()
        return [(r[0], r[1]) for r in rows]
    except Exception as e:
        logger.error(f"take_local_keys failed: {e}")
        conn.rollback()
        return []
    finally:
        conn.close()


def restore_local_keys(key_ids: List[int]) -> None:
    if not key_ids:
        return
    conn = _connect_db()
    try:
        c = conn.cursor()
        c.executemany("UPDATE product_keys SET is_used=0 WHERE id=?", [(i,) for i in key_ids])
        conn.commit()
    except Exception as e:
        logger.error(f"restore_local_keys failed: {e}")
        conn.rollback()
    finally:
        conn.close()


def _extract_api_keys(data: Any) -> List[str]:
    if isinstance(data, list):
        data = {"keys": data}
    if not isinstance(data, dict):
        return []
    candidates = [data.get("keys")]
    for wrapper in ("data", "result", "response"):
        node = data.get(wrapper)
        if isinstance(node, dict):
            candidates.append(node.get("keys"))
        elif isinstance(node, list):
            candidates.append(node)
    for cand in candidates:
        if isinstance(cand, list) and cand:
            out = []
            for item in cand:
                if isinstance(item, str) and item.strip():
                    out.append(item.strip())
                elif isinstance(item, dict):
                    for k in ("key", "license", "license_key", "key_text", "value"):
                        if item.get(k):
                            out.append(str(item[k]).strip())
                            break
            if out:
                return out
    return []


def _extract_panel_error(data: Any, status: int, raw: str = "") -> str:
    if isinstance(data, dict):
        err = data.get("error")
        if isinstance(err, dict):
            msg = str(err.get("message") or "").strip()
            code = str(err.get("code") or "").strip()
            if msg and code:
                return f"{code}: {msg}"
            if msg or code:
                return msg or code
        elif err:
            return str(err).strip()
        for key in ("message", "msg"):
            if data.get(key):
                return str(data[key]).strip()
    return f"Panel API HTTP {status}." if status >= 400 else (raw[:200].strip() or "Unknown API error.")


async def _panel_api_request(method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    cfg = get_reseller_config()
    if cfg["status"].upper() != "ON":
        return {"ok": False, "status": 0, "data": None, "error": "Reseller API is disabled by admin.", "raw": ""}
    if not cfg["url"]:
        return {"ok": False, "status": 0, "data": None, "error": "Panel API base URL not configured.", "raw": ""}
    if not cfg["api_key"]:
        return {"ok": False, "status": 0, "data": None, "error": "Panel API key not configured.", "raw": ""}

    headers = {
        "Accept": "application/json",
        "Authorization": f"Bearer {cfg['api_key']}",
        "User-Agent": cfg["user_agent"],
    }
    if body is not None:
        headers["Content-Type"] = "application/json"

    endpoint = f"{cfg['url']}{path}"
    raw = ""
    try:
        session = await get_http_session()
        async with session.request(method.upper(), endpoint, json=body, headers=headers) as resp:
            raw = await resp.text()
            try:
                data = json.loads(raw) if raw else {}
            except (json.JSONDecodeError, TypeError):
                data = None
            if resp.status >= 400 or data is None:
                err = _extract_panel_error(data, resp.status, raw)
                return {"ok": False, "status": resp.status, "data": data, "error": err, "raw": raw}
            return {"ok": True, "status": resp.status, "data": data, "error": None, "raw": raw}
    except asyncio.TimeoutError:
        return {"ok": False, "status": 0, "data": None, "error": "Panel API timed out.", "raw": raw}
    except Exception as e:
        logger.error(f"Panel API exception ({method} {path}): {e}")
        return {"ok": False, "status": 0, "data": None, "error": "Panel API connection failed.", "raw": raw}


async def fetch_panel_catalog() -> Dict[str, Any]:
    return await _panel_api_request("GET", "/api/v1/catalog")


async def fetch_panel_balance() -> Dict[str, Any]:
    return await _panel_api_request("GET", "/api/v1/balance")


def _infer_category_from_text(text: str) -> str:
    low = (text or "").lower()
    if "ios" in low:
        return "IOS PANEL"
    if "pc" in low or "windows" in low or "emulator" in low:
        return "PC PANEL"
    if "root" in low and "non" not in low:
        return "ANDROID ROOT PANEL"
    if "android" in low or "non root" in low or "non-root" in low:
        return "ANDROID NON ROOT PANEL"
    return "OTHER"


def _extract_catalog_items(data: Any) -> List[Dict[str, Any]]:
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    if not isinstance(data, dict):
        return []
    for key in ("data", "catalog", "products", "items", "result"):
        node = data.get(key)
        if isinstance(node, list):
            return [x for x in node if isinstance(x, dict)]
        if isinstance(node, dict):
            for sub in ("products", "items", "catalog", "data"):
                if isinstance(node.get(sub), list):
                    return [x for x in node[sub] if isinstance(x, dict)]
    return []


async def sync_catalog_from_api(update_existing: bool = True) -> Dict[str, Any]:
    res = await fetch_panel_catalog()
    if not res.get("ok"):
        return {
            "ok": False,
            "error": res.get("error") or "Failed to fetch catalog.",
            "added": 0,
            "updated": 0,
            "total_api_items": 0,
        }

    items = _extract_catalog_items(res.get("data"))
    if not items:
        return {
            "ok": True,
            "error": None,
            "added": 0,
            "updated": 0,
            "total_api_items": 0,
        }

    usd_rate = get_usd_rate()
    added = 0
    updated = 0

    conn = _connect_db()
    try:
        c = conn.cursor()
        for item in items:
            pid = str(
                item.get("id")
                or item.get("product_id")
                or item.get("sku")
                or item.get("pid")
                or ""
            ).strip()
            if not pid:
                continue

            raw_panel = str(
                item.get("panel_name")
                or item.get("panel")
                or item.get("group")
                or item.get("brand")
                or item.get("category_name")
                or ""
            ).strip()
            raw_name = str(
                item.get("name")
                or item.get("title")
                or item.get("product_name")
                or f"Panel {pid}"
            ).strip()
            raw_dur = str(
                item.get("duration")
                or item.get("validity")
                or item.get("period")
                or ""
            ).strip()

            panel_name, duration_str = _canonical_panel_folder(raw_panel, raw_name, raw_dur)
            device_limit = str(item.get("device_limit") or item.get("devices") or "1 Device").strip()
            apk_link = str(item.get("apk_link") or item.get("download_url") or "").strip()
            key_type = str(item.get("key_type") or "V2").upper()
            if key_type not in ("V1", "V2"):
                key_type = "V2"

            raw_cat = str(item.get("category") or "").strip()
            category = (
                raw_cat.upper()
                if raw_cat.upper() in FIXED_CATEGORIES
                else _infer_category_from_text(f"{raw_cat} {panel_name} {raw_name}")
            )

            if item.get("price_inr") is not None:
                base_inr = safe_float(item.get("price_inr"), 0.0)
            else:
                unit_val = safe_float(item.get("price") or item.get("unit_price") or item.get("cost"), 0.0)
                currency = str(item.get("currency") or "USD").upper()
                base_inr = round(unit_val * usd_rate, 2) if currency == "USD" else round(unit_val, 2)

            reseller_inr = (
                safe_float(item.get("reseller_price_inr"), 0.0)
                or safe_float(item.get("reseller_price"), 0.0)
                or round(base_inr * 0.85, 2)
            )
            if reseller_inr <= 0 and base_inr > 0:
                reseller_inr = base_inr

            existing = c.execute(
                "SELECT id, price_inr, reseller_price FROM products WHERE product_pid=?",
                (pid,)
            ).fetchone()

            if existing:
                if update_existing:
                    existing_id = existing[0]
                    new_price = base_inr if base_inr > 0 else safe_float(existing[1], 0.0)
                    new_rprice = reseller_inr if reseller_inr > 0 else safe_float(existing[2], new_price)
                    c.execute(
                        "UPDATE products SET category=?, panel_name=?, name=?, price_inr=?, reseller_price=?, "
                        "validity=?, duration_string=?, device_limit=?, key_type=?, is_active=1, "
                        "apk_link=CASE WHEN apk_link='' THEN ? ELSE apk_link END "
                        "WHERE id=?",
                        (
                            category, panel_name, duration_str, new_price, new_rprice,
                            duration_str, duration_str, device_limit, key_type, apk_link, existing_id
                        )
                    )
                    updated += 1
            else:
                c.execute(
                    "INSERT INTO products (category, panel_name, name, price_inr, reseller_price, stock, "
                    "apk_link, validity, device_limit, is_active, product_pid, duration_string, key_type) "
                    "VALUES (?, ?, ?, ?, ?, 0, ?, ?, ?, 1, ?, ?, ?)",
                    (
                        category, panel_name, duration_str, base_inr, reseller_inr,
                        apk_link, duration_str, device_limit, pid, duration_str, key_type
                    )
                )
                added += 1

        conn.commit()
    except Exception as e:
        logger.error(f"sync_catalog_from_api DB error: {e}")
        conn.rollback()
        return {"ok": False, "error": str(e), "added": added, "updated": updated, "total_api_items": len(items)}
    finally:
        conn.close()

    return {"ok": True, "error": None, "added": added, "updated": updated, "total_api_items": len(items)}


async def call_reseller_api(
    product_pid: str,
    duration: str = "",
    quantity: int = 1,
    android_id: Optional[str] = None
) -> Dict[str, Any]:
    pid = (product_pid or "").strip()
    if not pid or pid.lower() in ("none", "null", "0"):
        return {"success": False, "keys": [], "error": "Product PID not configured.", "raw": ""}

    body: Dict[str, Any] = {"product_id": pid, "quantity": max(1, int(quantity))}
    res = await _panel_api_request("POST", "/api/v1/generate", body=body)
    if not res["ok"]:
        return {"success": False, "keys": [], "error": res["error"], "raw": res["raw"]}

    data = res["data"]
    keys = _extract_api_keys(data)
    if keys:
        inner = data.get("data") if isinstance(data, dict) and isinstance(data.get("data"), dict) else {}
        api_order_id = ""
        if isinstance(data, dict):
            api_order_id = str(
                inner.get("order_id")
                or inner.get("orderId")
                or inner.get("id")
                or inner.get("reference")
                or data.get("order_id")
                or data.get("orderId")
                or ""
            )
        return {"success": True, "keys": keys, "error": None, "raw": res["raw"], "api_order_id": api_order_id}

    err_msg = _extract_panel_error(data, res["status"], res["raw"])
    return {"success": False, "keys": [], "error": err_msg or "Out of Stock / Please Contact Admin", "raw": res["raw"]}


async def fulfill_keys(prod_id: int, quantity: int = 1, android_id: Optional[str] = None) -> Dict[str, Any]:
    quantity = max(1, int(quantity))
    prod = db_query(
        "SELECT product_pid, duration_string, key_type FROM products WHERE id=?",
        (prod_id,), fetchone=True, commit=False
    )
    if not prod:
        return {"success": False, "keys": [], "source": None, "error": "Product not found."}
    product_pid, duration_string, key_type = prod[0] or "", prod[1] or "", (prod[2] or "V2")

    local_rows = take_local_keys(prod_id, quantity)
    if len(local_rows) >= quantity:
        return {"success": True, "keys": [r[1] for r in local_rows[:quantity]], "source": "LOCAL", "error": None}

    need = quantity - len(local_rows)
    api_android = android_id if str(key_type).upper() == "V1" else None
    api_res = await call_reseller_api(product_pid, duration_string, need, api_android)

    if api_res.get("success") and len(api_res.get("keys", [])) >= need:
        api_keys = api_res["keys"][:need]
        source = "LOCAL+API" if local_rows else "API"
        return {
            "success": True,
            "keys": [r[1] for r in local_rows] + api_keys,
            "source": source,
            "error": None,
            "api_order_id": api_res.get("api_order_id", "")
        }

    if local_rows:
        restore_local_keys([r[0] for r in local_rows])
        db_query("UPDATE products SET stock = stock + ? WHERE id=?", (len(local_rows), prod_id))
    return {"success": False, "keys": [], "source": None, "error": api_res.get("error") or "Out of Stock / Please Contact Admin"}


def _credit_referral_commission_in_tx(
    c: sqlite3.Cursor,
    buyer_id: int,
    order_id: int,
    paid_amount: float,
    now_str: str,
) -> Optional[Dict[str, Any]]:
    if paid_amount <= 0 or order_id <= 0:
        return None
    if get_setting("referral_commission_status", "ON").upper() != "ON":
        return None

    rate = safe_float(get_setting("referral_commission_rate", "5.0"), 5.0)
    if rate <= 0:
        return None

    row = c.execute("SELECT referred_by FROM users WHERE user_id=?", (buyer_id,)).fetchone()
    if not row or not row[0]:
        return None

    referrer_id = safe_int(row[0], 0)
    if not referrer_id or referrer_id == buyer_id:
        return None

    ref_user = c.execute("SELECT is_banned FROM users WHERE user_id=?", (referrer_id,)).fetchone()
    if not ref_user or safe_int(ref_user[0], 0) == 1:
        return None

    if c.execute("SELECT id FROM referral_commissions WHERE order_id=?", (order_id,)).fetchone():
        return None

    commission = round(paid_amount * (rate / 100.0), 2)
    if commission <= 0:
        return None

    c.execute(
        "UPDATE users SET balance = balance + ?, referral_earnings = referral_earnings + ? WHERE user_id=?",
        (commission, commission, referrer_id)
    )
    c.execute(
        "INSERT INTO referral_commissions (referrer_id, buyer_id, order_id, purchase_amount, commission_rate, commission_amount, level, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, 1, ?)",
        (referrer_id, buyer_id, order_id, paid_amount, rate, commission, now_str)
    )
    return {"referrer_id": referrer_id, "buyer_id": buyer_id, "commission": commission, "rate": rate}


# ==============================================================================
# 9. SGVIP & MANUAL USD VERIFICATION FLOW
# ==============================================================================
async def create_sgvip_order(user_id: int, amount: float, order_id: str, mobile: str = "9999999999") -> Dict[str, Any]:
    token = get_setting("sgvip_token", SGVIP_API_TOKEN)
    if not token:
        return {"status": False, "message": "SGVIP API token not configured"}

    payload = {
        "customer_mobile": mobile or "9999999999",
        "user_token": token,
        "amount": str(amount),
        "order_id": order_id,
        "redirect_url": SGVIP_REDIRECT_URL,
        "remark1": f"Deposit for {user_id}",
        "remark2": "Wallet Topup",
    }

    session = await get_http_session()
    try:
        async with session.post(SGVIP_CREATE_ORDER_URL, data=payload) as resp:
            try:
                result = await resp.json(content_type=None)
            except Exception:
                return {"status": False, "message": "Failed to parse response"}
            if resp.status != 200 and isinstance(result, dict):
                result.setdefault("status", False)
            return result if isinstance(result, dict) else {"status": False, "message": "Invalid response"}
    except Exception as e:
        logger.error(f"SGVIP Create Order API Error: {e}")
        return {"status": False, "message": str(e)}


async def check_sgvip_order_status(order_id: str, gateway_order_id: Optional[str] = None) -> Dict[str, Any]:
    token = get_setting("sgvip_token", SGVIP_API_TOKEN)
    if not token:
        return {"status": "ERROR", "message": "SGVIP API token not configured"}

    ids_to_try = [order_id]
    if gateway_order_id and gateway_order_id != order_id:
        ids_to_try.append(gateway_order_id)

    last_result: Dict[str, Any] = {"status": "ERROR", "message": "Unknown error"}
    session = await get_http_session()
    for oid in ids_to_try:
        payload = {"user_token": token, "order_id": oid}
        try:
            async with session.post(SGVIP_CHECK_STATUS_URL, data=payload) as resp:
                try:
                    result = await resp.json(content_type=None)
                except Exception:
                    last_result = {"status": "ERROR", "message": "Failed to parse response"}
                    continue
                if not isinstance(result, dict):
                    last_result = {"status": "ERROR", "message": "Invalid response"}
                    continue
                last_result = result
                if str(result.get("status", "")).upper() in ("COMPLETED", "SUCCESS", "PENDING", "PROCESSING", "FAILED", "EXPIRED"):
                    return result
        except Exception as e:
            logger.error(f"SGVIP Check Status API Error: {e}")
            last_result = {"status": "ERROR", "message": str(e)}
    return last_result


async def run_payment_verification(user_id: int, order_id: str, reply_target: Any) -> None:
    lang = get_user_lang(user_id)
    txn = db_query("SELECT amount_inr, status, timestamp, qr_url, upi_id, expires_at FROM transactions WHERE order_id=?", (order_id,), fetchone=True, commit=False)
    if not txn:
        err = f"{get_emoji('shield_icon')} Invalid Order ID!"
        if isinstance(reply_target, CallbackQuery):
            await reply_target.answer(err, show_alert=True)
        else:
            await reply_target.answer(err)
        return

    if txn[5] and time.time() > txn[5] and txn[1] == 'pending':
        db_query("UPDATE transactions SET status='expired' WHERE order_id=?", (order_id,))
        err_msg = f"{get_emoji('info_icon')} <b>Order Expired!</b>\nPlease generate a new payment request."
        if isinstance(reply_target, CallbackQuery):
            await reply_target.message.edit_text(err_msg, reply_markup=back_kb("back_main", lang), parse_mode='HTML')
        else:
            await reply_target.answer(err_msg, reply_markup=back_kb("back_main", lang))
        return

    if txn[1] == 'paid':
        msg = f"{get_emoji('check_icon')} Already credited to your wallet."
        if isinstance(reply_target, CallbackQuery):
            await reply_target.answer(msg, show_alert=True)
        else:
            await reply_target.answer(msg)
        return
    elif txn[1] == 'expired':
        msg = f"{get_emoji('info_icon')} This order has expired."
        if isinstance(reply_target, CallbackQuery):
            await reply_target.answer(msg, show_alert=True)
        else:
            await reply_target.answer(msg)
        return

    result = await check_sgvip_order_status(order_id, txn[4])
    status_val = str(result.get("status", "")).upper()

    if status_val in ("COMPLETED", "SUCCESS"):
        txn_data = result.get("result", {}) or {}
        utr = txn_data.get("utr", "N/A")
        amount_received = safe_float(txn_data.get("amount"), txn[0])
        if amount_received <= 0:
            amount_received = txn[0]
        payment_time = txn_data.get("date", "")
        gateway_ref = txn_data.get("orderId", order_id)

        async with _DB_LOCK:
            cur = db_query("SELECT status FROM transactions WHERE order_id=?", (order_id,), fetchone=True, commit=False)
            if cur and cur[0] == "pending":
                db_query("UPDATE transactions SET status='paid' WHERE order_id=?", (order_id,))
                db_query("UPDATE users SET balance = balance + ? WHERE user_id=?", (amount_received, user_id))
                invalidate_user_cache(user_id)

        success_msg = (
            f"{get_emoji('check_icon')} <b>PAYMENT VERIFIED!</b>\n\n"
            f"{get_emoji('wallet')} {fmt_curr(amount_received)} added to your wallet.\n"
            f"{get_emoji('redeem_icon')} UTR: <code>{utr}</code>\n"
            f"{get_emoji('grid_id')} Order: <code>{gateway_ref}</code>\n"
            f"{get_emoji('joined_grid')} Time: {payment_time}"
        )
        if isinstance(reply_target, CallbackQuery):
            await reply_target.message.edit_text(success_msg, reply_markup=back_kb("back_main", lang), parse_mode='HTML')
        else:
            await reply_target.answer(success_msg, reply_markup=back_kb("back_main", lang))

        asyncio.create_task(send_advanced_notification(user_id, "DEPOSIT", amount_received, product=str(gateway_ref), gateway="SGVIP"))
        log_activity(user_id, "DEPOSIT_SUCCESS", f"Amount: {amount_received}, Gateway: SGVIP, Order: {order_id}, UTR: {utr}")

    elif status_val in ("PENDING", "PROCESSING"):
        pending_msg = f"Payment Status: PENDING\n\n{result.get('message', 'Payment not received yet')}"
        if isinstance(reply_target, CallbackQuery):
            await reply_target.answer(pending_msg, show_alert=True)
        else:
            await reply_target.answer(pending_msg)
    elif status_val in ("FAILED", "EXPIRED"):
        fail_msg = f"Payment Failed/Expired\n\n{result.get('message', 'This order was not completed.')}"
        if isinstance(reply_target, CallbackQuery):
            await reply_target.answer(fail_msg, show_alert=True)
        else:
            await reply_target.answer(fail_msg)
    else:
        err = f"Gateway Error: {result.get('message', 'Unknown Error')}"
        if isinstance(reply_target, CallbackQuery):
            await reply_target.answer(err, show_alert=True)
        else:
            await reply_target.answer(err)


async def _check_single_pending_txn(token: str, txn: Tuple[Any, ...]) -> None:
    order_id, user_id, amount, ts, expires_at, gateway_order_id = txn
    if expires_at and time.time() > expires_at:
        db_query("UPDATE transactions SET status='expired' WHERE order_id=?", (order_id,))
        try:
            await bot.send_message(user_id, f"{get_emoji('info_icon')} <b>Order Expired!</b>\nOrder <code>{order_id}</code> expired.", parse_mode='HTML')
        except Exception:
            pass
        return
    result = await check_sgvip_order_status(order_id, gateway_order_id)
    if str(result.get("status", "")).upper() in ("COMPLETED", "SUCCESS"):
        txn_data = result.get("result", {}) or {}
        amount_received = safe_float(txn_data.get("amount"), amount) or amount
        utr = txn_data.get("utr", "N/A")
        gateway_ref = txn_data.get("orderId", order_id)
        async with _DB_LOCK:
            cur = db_query("SELECT status FROM transactions WHERE order_id=?", (order_id,), fetchone=True, commit=False)
            if cur and cur[0] == "pending":
                db_query("UPDATE transactions SET status='paid' WHERE order_id=?", (order_id,))
                db_query("UPDATE users SET balance = balance + ? WHERE user_id=?", (amount_received, user_id))
                invalidate_user_cache(user_id)
        try:
            await bot.send_message(
                user_id,
                f"{get_emoji('check_icon')} <b>AUTO-VERIFIED!</b>\n\n{get_emoji('wallet')} {fmt_curr(amount_received)} added!\n{get_emoji('redeem_icon')} UTR: <code>{utr}</code>\n{get_emoji('grid_id')} Order: <code>{gateway_ref}</code>",
                parse_mode='HTML'
            )
        except Exception:
            pass
        asyncio.create_task(send_advanced_notification(user_id, "DEPOSIT", amount_received, product=str(gateway_ref), gateway="SGVIP Auto"))


async def auto_verify_task() -> None:
    while True:
        await asyncio.sleep(30)
        token = get_setting("sgvip_token", "")
        if not token:
            continue
        pending_txns = db_query("SELECT order_id, user_id, amount_inr, timestamp, expires_at, upi_id FROM transactions WHERE status='pending'", fetchall=True, commit=False)
        if not pending_txns:
            continue
        await asyncio.gather(*(_check_single_pending_txn(token, txn) for txn in pending_txns))


async def start_usd_verification_prompt(user_id: int, usd_amount: float, state: FSMContext, target: Any) -> None:
    lang = get_user_lang(user_id)
    rate = get_usd_rate()
    inr_equiv = round(usd_amount * rate, 2)
    binance_id = get_binance_id()

    await state.set_state(UserStates.wait_for_usd_screenshot)
    await state.update_data(usd_amount=usd_amount, usd_rate=rate, inr_equiv=inr_equiv)

    text = (
        f"{get_emoji('money_icon')} <b>USD PAYMENT VERIFICATION</b> {get_emoji('shield_icon')}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"{get_emoji('money_icon')} <b>USD Amount:</b> {fmt_usd(usd_amount)}\n"
        f"{get_emoji('info_icon')} <b>Rate:</b> 1 USD = ₹{rate:.2f}\n"
        f"{get_emoji('wallet')} <b>Wallet Credit (after approval):</b> {fmt_curr(inr_equiv)}\n"
        f"{get_emoji('add_balance')} <b>Binance ID:</b> <code>{html.escape(binance_id)}</code>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"{get_emoji('point_down')} <b>Step 1:</b> Send <b>{fmt_usd(usd_amount)}</b> to the Binance ID above, then send your <b>Payment Screenshot (Photo)</b> here.\n"
        f"{get_emoji('info_icon')} <i>Balance will NOT be added until admin approves your proof.</i>"
    )
    kb = back_kb("gateway_usd", lang)
    if isinstance(target, CallbackQuery):
        await safe_edit_message(target, text, kb)
    else:
        await target.answer(text, reply_markup=kb, parse_mode='HTML')


@dp.message(UserStates.wait_for_usd_screenshot, F.photo)
async def usd_receive_screenshot(message: Message, state: FSMContext):
    lang = get_user_lang(message.from_user.id)
    photo_file_id = message.photo[-1].file_id
    await state.update_data(usd_photo_file_id=photo_file_id)
    await state.set_state(UserStates.wait_for_usd_transfer_id)

    await message.answer(
        f"{get_emoji('check_icon')} <b>Screenshot received!</b>\n\n"
        f"{get_emoji('redeem_icon')} <b>Step 2:</b> Now send your <b>Transfer ID / Transaction ID</b> as a text message:",
        reply_markup=back_kb("gateway_usd", lang),
        parse_mode='HTML'
    )


@dp.message(UserStates.wait_for_usd_screenshot)
async def usd_expect_screenshot(message: Message):
    lang = get_user_lang(message.from_user.id)
    await message.answer(
        f"{get_emoji('info_icon')} Please send a valid <b>Screenshot (Photo)</b> of your USD payment.",
        reply_markup=back_kb("gateway_usd", lang),
        parse_mode='HTML'
    )


@dp.message(UserStates.wait_for_usd_transfer_id, F.text)
async def usd_receive_transfer_id(message: Message, state: FSMContext):
    user = message.from_user
    lang = get_user_lang(user.id)
    transfer_id = (message.text or "").strip()
    if len(transfer_id) < 4:
        return await message.answer(
            f"{get_emoji('shield_icon')} Please enter a valid <b>Transfer ID / TxID</b>.",
            reply_markup=back_kb("gateway_usd", lang),
            parse_mode='HTML'
        )

    data = await state.get_data()
    usd_amount = safe_float(data.get("usd_amount"), 0.0)
    rate = safe_float(data.get("usd_rate"), get_usd_rate())
    inr_equiv = round(usd_amount * rate, 2)
    photo_file_id = data.get("usd_photo_file_id", "")
    await state.clear()

    if usd_amount <= 0 or not photo_file_id:
        return await message.answer(
            f"{get_emoji('info_icon')} Session expired. Please start again.",
            reply_markup=main_menu_kb(user.id, lang),
            parse_mode='HTML'
        )

    req_id = f"USDREQ{user.id}{int(time.time())}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    db_query(
        "INSERT INTO pending_usd_deposits (req_id, user_id, amount_usd, inr_equiv, usd_rate, photo_file_id, transfer_id, status, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)",
        (req_id, user.id, usd_amount, inr_equiv, rate, photo_file_id, transfer_id, now_str)
    )
    log_activity(user.id, "USD_DEPOSIT_SUBMITTED", f"Req: {req_id}, USD: {usd_amount}, TxID: {transfer_id}")

    await message.answer(
        f"{get_emoji('check_icon')} <b>USD Deposit Request Submitted!</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"{get_emoji('grid_id')} <b>Request ID:</b> <code>{req_id}</code>\n"
        f"{get_emoji('money_icon')} <b>USD Amount:</b> {fmt_usd(usd_amount)}\n"
        f"{get_emoji('wallet')} <b>Expected Credit:</b> {fmt_curr(inr_equiv)}\n"
        f"{get_emoji('redeem_icon')} <b>Transfer ID:</b> <code>{html.escape(transfer_id)}</code>\n"
        f"{get_emoji('info_icon')} <b>Status:</b> Pending Admin Approval\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"Your balance will be added once admin approves.",
        reply_markup=main_menu_kb(user.id, lang),
        parse_mode='HTML'
    )

    uname = f"@{user.username}" if user.username else "None"
    admin_caption = (
        f"{get_emoji('money_icon')} <b>NEW USD DEPOSIT REQUEST</b> {get_emoji('shield_icon')}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"{get_emoji('grid_id')} <b>Request ID:</b> <code>{req_id}</code>\n"
        f"{get_emoji('name')} <b>User:</b> {html.escape(user.full_name)} (<code>{user.id}</code>)\n"
        f"{get_emoji('telegram')} <b>Username:</b> {html.escape(uname)}\n"
        f"{get_emoji('money_icon')} <b>USD Amount:</b> <b>{fmt_usd(usd_amount)}</b>\n"
        f"{get_emoji('info_icon')} <b>Rate:</b> 1 USD = ₹{rate:.2f}\n"
        f"{get_emoji('wallet')} <b>Credit Amount:</b> <b>{fmt_curr(inr_equiv)}</b>\n"
        f"{get_emoji('redeem_icon')} <b>Transfer ID:</b> <code>{html.escape(transfer_id)}</code>\n"
        f"{get_emoji('joined_grid')} <b>Time:</b> {now_str}\n"
        f"{get_emoji('info_icon')} <b>Status:</b> PENDING"
    )
    admin_review_kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            btn("Approve USD", callback_data=f"usd_approve_{req_id}"),
            btn("Reject", callback_data=f"usd_reject_{req_id}"),
        ]
    ])
    try:
        await bot.send_photo(
            chat_id=ADMIN_ID,
            photo=photo_file_id,
            caption=admin_caption,
            reply_markup=admin_review_kb,
            parse_mode='HTML'
        )
    except Exception as e:
        logger.error(f"Failed to send USD proof to admin: {e}")


@dp.callback_query(F.data.startswith("usd_approve_"))
async def admin_approve_usd_deposit(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return await call.answer("Admin only.", show_alert=True)

    req_id = call.data.split("usd_approve_", 1)[1]
    row = db_query(
        "SELECT user_id, amount_usd, inr_equiv, usd_rate, transfer_id, status FROM pending_usd_deposits WHERE req_id=?",
        (req_id,), fetchone=True, commit=False
    )
    if not row:
        return await call.answer("Request not found.", show_alert=True)

    target_uid, usd_amount, inr_equiv, rate, transfer_id, status = row
    if status != "pending":
        return await call.answer(f"Already {status}.", show_alert=True)

    inr_equiv = round(safe_float(inr_equiv, usd_amount * safe_float(rate, get_usd_rate())), 2)
    now_ts = int(time.time())

    async with _DB_LOCK:
        db_query("UPDATE pending_usd_deposits SET status='approved' WHERE req_id=?", (req_id,))
        db_query("UPDATE users SET balance = balance + ? WHERE user_id=?", (inr_equiv, target_uid))
        invalidate_user_cache(target_uid)
        db_query(
            "INSERT OR IGNORE INTO crypto_txns (txid, user_id, amount_usdt, timestamp) VALUES (?, ?, ?, ?)",
            (f"{req_id}:{transfer_id}", target_uid, usd_amount, now_ts)
        )
        db_query(
            "INSERT INTO transactions (order_id, user_id, amount_inr, status, timestamp, qr_url, upi_id, expires_at) VALUES (?, ?, ?, 'paid', ?, '', ?, ?)",
            (req_id, target_uid, inr_equiv, now_ts, f"USD:{transfer_id}", now_ts)
        )
    log_activity(target_uid, "USD_DEPOSIT_APPROVED", f"Req: {req_id}, USD: {usd_amount}, INR: {inr_equiv}, TxID: {transfer_id}")

    await call.answer("USD Balance Approved & Added!", show_alert=True)
    try:
        updated_cap = (call.message.caption or "") + f"\n\n{get_emoji('check_icon')} <b>APPROVED</b> ({fmt_curr(inr_equiv)} added)"
        await call.message.edit_caption(caption=updated_cap, reply_markup=None, parse_mode='HTML')
    except Exception:
        pass

    u_lang = get_user_lang(target_uid)
    try:
        await bot.send_message(
            chat_id=target_uid,
            text=(
                f"{get_emoji('check_icon')} {tr('usd_added_title', u_lang)}\n\n"
                f"{get_emoji('money_icon')} <b>USD Amount:</b> {fmt_usd(usd_amount)}\n"
                f"{get_emoji('info_icon')} {tr('usd_rate_line', u_lang, rate=rate)}\n"
                f"{get_emoji('wallet')} <b>Balance Added:</b> {fmt_curr(inr_equiv)}\n"
                f"{get_emoji('redeem_icon')} <b>Transfer ID:</b> <code>{html.escape(transfer_id)}</code>\n"
                f"{get_emoji('grid_id')} <b>Request ID:</b> <code>{req_id}</code>"
            ),
            parse_mode='HTML'
        )
    except Exception as e:
        logger.error(f"Failed to notify user {target_uid} on USD approval: {e}")

    asyncio.create_task(send_advanced_notification(
        target_uid,
        "DEPOSIT",
        inr_equiv,
        product=f"{req_id} | TxID: {transfer_id} ({fmt_usd(usd_amount)})",
        gateway="USD Approved"
    ))


@dp.callback_query(F.data.startswith("usd_reject_"))
async def admin_reject_usd_deposit(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return await call.answer("Admin only.", show_alert=True)

    req_id = call.data.split("usd_reject_", 1)[1]
    row = db_query(
        "SELECT user_id, amount_usd, transfer_id, status FROM pending_usd_deposits WHERE req_id=?",
        (req_id,), fetchone=True, commit=False
    )
    if not row:
        return await call.answer("Request not found.", show_alert=True)

    target_uid, usd_amount, transfer_id, status = row
    if status != "pending":
        return await call.answer(f"Already {status}.", show_alert=True)

    db_query("UPDATE pending_usd_deposits SET status='rejected' WHERE req_id=?", (req_id,))
    log_activity(target_uid, "USD_DEPOSIT_REJECTED", f"Req: {req_id}, USD: {usd_amount}, TxID: {transfer_id}")

    await call.answer("USD Request Rejected.", show_alert=True)
    try:
        updated_cap = (call.message.caption or "") + f"\n\n{get_emoji('shield_icon')} <b>REJECTED</b>"
        await call.message.edit_caption(caption=updated_cap, reply_markup=None, parse_mode='HTML')
    except Exception:
        pass

    try:
        await bot.send_message(
            chat_id=target_uid,
            text=(
                f"{get_emoji('shield_icon')} <b>USD Deposit Rejected</b>\n\n"
                f"{get_emoji('money_icon')} <b>USD Amount:</b> {fmt_usd(usd_amount)}\n"
                f"{get_emoji('redeem_icon')} <b>Transfer ID:</b> <code>{html.escape(transfer_id)}</code>\n"
                f"{get_emoji('grid_id')} <b>Request ID:</b> <code>{req_id}</code>\n"
                f"{get_emoji('support')} Support: {ADMIN_CONTACT}"
            ),
            parse_mode='HTML'
        )
    except Exception:
        pass


# ==============================================================================
# 10. ONBOARDING, REFERRAL TRACKING, LANGUAGE & START
# ==============================================================================
@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    if WELCOME_STICKER_ID and not WELCOME_STICKER_ID.endswith("..."):
        try:
            await message.answer_sticker(WELCOME_STICKER_ID)
        except Exception:
            pass

    args = (message.text or "").split(maxsplit=1)
    start_param = args[1].strip() if len(args) > 1 else ""

    if start_param.startswith("v_"):
        order_id = start_param.split("v_", 1)[1]
        msg = await message.answer(f"{get_emoji('info_icon')} <b>Verifying payment...</b>", parse_mode='HTML')
        await run_payment_verification(message.from_user.id, order_id, msg)
        return

    referrer_id: Optional[int] = None
    if start_param.startswith("ref_"):
        ref_str = start_param.split("ref_", 1)[1]
        if ref_str.isdigit() and int(ref_str) != message.from_user.id:
            referrer_id = int(ref_str)

    user = db_query("SELECT phone, language, referred_by FROM users WHERE user_id=?", (message.from_user.id,), fetchone=True, commit=False)
    current_username = message.from_user.username or ""

    if not user:
        db_query(
            "INSERT OR IGNORE INTO users (user_id, first_name, username, joined_date, language, referred_by) VALUES (?, ?, ?, ?, 'en', ?)",
            (message.from_user.id, message.from_user.first_name, current_username, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), referrer_id)
        )
        invalidate_user_cache(message.from_user.id)
        log_activity(message.from_user.id, "ACCOUNT_CREATED", f"Ref: {referrer_id}")

        if referrer_id and get_setting("referral_status", "ON") == "ON":
            ref_exists = db_query("SELECT user_id FROM users WHERE user_id=?", (referrer_id,), fetchone=True, commit=False)
            bonus = safe_float(get_setting("referral_bonus", "5.0"), 5.0)
            if ref_exists and bonus > 0:
                db_query(
                    "UPDATE users SET balance = balance + ?, referrals_count = referrals_count + 1, referral_earnings = referral_earnings + ? WHERE user_id=?",
                    (bonus, bonus, referrer_id)
                )
                invalidate_user_cache(referrer_id)
                log_activity(referrer_id, "REFERRAL_BONUS", f"Invited {message.from_user.id}, Bonus: {bonus}")
                try:
                    await bot.send_message(
                        referrer_id,
                        f"{get_emoji('referral')} <b>NEW REFERRAL JOINED!</b> {get_emoji('check_icon')}\n\n"
                        f"{get_emoji('name')} <b>User:</b> {html.escape(message.from_user.first_name)} (<code>{message.from_user.id}</code>)\n"
                        f"{get_emoji('wallet')} <b>Reward Added:</b> {fmt_curr(bonus)}",
                        parse_mode='HTML'
                    )
                except Exception:
                    pass
    else:
        db_query("UPDATE users SET username=?, first_name=? WHERE user_id=?", (current_username, message.from_user.first_name, message.from_user.id))
        invalidate_user_cache(message.from_user.id)

    log_activity(message.from_user.id, "CMD_START")
    await send_main_menu(message)


async def send_main_menu(ctx: Any):
    uid = ctx.from_user.id if ctx.from_user else None
    lang = get_user_lang(uid)
    text = get_ui_text("start_menu", lang=lang)
    if not text.strip():
        text = "<b>PG PANEL STORE</b>\nSelect an option below:"
    kb = main_menu_kb(uid, lang=lang)
    if isinstance(ctx, Message):
        try:
            await ctx.answer(text, reply_markup=kb, parse_mode='HTML')
        except Exception as e:
            logger.warning(f"send_main_menu HTML fallback: {e}")
            plain = re.sub(r"<[^>]+>", "", text)
            await ctx.answer(plain, reply_markup=kb, parse_mode=None)
    else:
        await safe_edit_message(ctx, text, kb)


@dp.callback_query(F.data == "back_main")
async def back_main(call: CallbackQuery, state: FSMContext):
    await call.answer()
    await state.clear()
    await send_main_menu(call)


@dp.callback_query(F.data == "menu_language")
async def menu_language(call: CallbackQuery):
    await call.answer()
    lang = get_user_lang(call.from_user.id)
    text = f"{get_emoji('language')} {tr('select_language_title', lang)}"
    await safe_edit_message(call, text, language_kb(lang))


@dp.callback_query(F.data.startswith("set_lang_"))
async def set_language_callback(call: CallbackQuery):
    code = call.data.split("set_lang_", 1)[1]
    new_lang = set_user_lang(call.from_user.id, code)
    await call.answer(tr("language_changed", new_lang), show_alert=False)
    text = get_ui_text("start_menu", lang=new_lang)
    kb = main_menu_kb(call.from_user.id, lang=new_lang)
    await safe_edit_message(call, text, kb)


# ==============================================================================
# 10B. LUCKY DRAW & REFER & EARN FEATURES
# ==============================================================================
@dp.callback_query(F.data == "menu_lucky_draw")
async def menu_lucky_draw(call: CallbackQuery):
    await call.answer()
    user_id = call.from_user.id
    lang = get_user_lang(user_id)
    if get_setting("lucky_draw_status", "ON") != "ON":
        return await call.answer("Lucky Draw is currently disabled.", show_alert=True)

    daily_limit = max(1, safe_int(get_setting("daily_spin_limit", "1"), 1))
    today_str = datetime.now().strftime("%Y-%m-%d")
    u = db_query("SELECT last_spin, spins_today, balance FROM users WHERE user_id=?", (user_id,), fetchone=True, commit=False)
    last_spin = u[0] if u else ""
    spins_today = safe_int(u[1], 0) if (u and last_spin == today_str) else 0
    remaining = max(0, daily_limit - spins_today)

    rewards = db_query("SELECT amount FROM spin_rewards ORDER BY amount ASC", fetchall=True, commit=False) or []
    reward_list = ", ".join([fmt_curr(safe_float(r[0])) for r in rewards]) if rewards else "₹1.00 - ₹25.00"

    text = (
        f"{get_emoji('lucky_draw')} {tr('lucky_draw_title', lang)} {get_emoji('lucky_draw')}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"{tr('lucky_draw_desc', lang)}\n\n"
        f"{get_emoji('money_icon')} <b>Possible Prizes:</b> {reward_list}\n"
        f"{get_emoji('info_icon')} <b>Spins Left Today:</b> <b>{remaining} / {daily_limit}</b>\n"
        f"{get_emoji('wallet')} <b>Current Balance:</b> {fmt_curr(safe_float(u[2]) if u else 0.0)}"
    )

    kb_rows = []
    if remaining > 0:
        kb_rows.append([btn(tr('btn_spin_now', lang), callback_data="execute_lucky_spin")])
    kb_rows.append([btn(tr('btn_back', lang), callback_data="back_main")])
    await safe_edit_message(call, text, InlineKeyboardMarkup(inline_keyboard=kb_rows))


@dp.callback_query(F.data == "execute_lucky_spin")
async def execute_lucky_spin(call: CallbackQuery):
    user_id = call.from_user.id
    lang = get_user_lang(user_id)
    if get_setting("lucky_draw_status", "ON") != "ON":
        return await call.answer("Lucky Draw is currently disabled.", show_alert=True)

    daily_limit = max(1, safe_int(get_setting("daily_spin_limit", "1"), 1))
    today_str = datetime.now().strftime("%Y-%m-%d")
    u = db_query("SELECT last_spin, spins_today, balance FROM users WHERE user_id=?", (user_id,), fetchone=True, commit=False)
    last_spin = u[0] if u else ""
    spins_today = safe_int(u[1], 0) if (u and last_spin == today_str) else 0

    if spins_today >= daily_limit:
        return await call.answer("No spins left today! Come back tomorrow.", show_alert=True)

    rewards = db_query("SELECT amount FROM spin_rewards", fetchall=True, commit=False) or []
    prize = round(safe_float(random.choice(rewards)[0], 2.0), 2) if rewards else 2.0

    new_spins = spins_today + 1
    db_query(
        "UPDATE users SET balance = balance + ?, last_spin=?, spins_today=? WHERE user_id=?",
        (prize, today_str, new_spins, user_id)
    )
    invalidate_user_cache(user_id)
    log_activity(user_id, "LUCKY_DRAW_WIN", f"Prize: {prize}")

    await call.answer(f"Congratulations! You won {fmt_curr(prize)}!", show_alert=True)
    new_bal = safe_float(u[2], 0.0) + prize if u else prize
    text = (
        f"{get_emoji('check_icon')} <b>CONGRATULATIONS!</b> {get_emoji('lucky_draw')}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"{get_emoji('money_icon')} <b>You Won:</b> <b>{fmt_curr(prize)}</b>\n"
        f"{get_emoji('wallet')} <b>Updated Balance:</b> {fmt_curr(new_bal)}\n"
        f"{get_emoji('info_icon')} <b>Spins Left Today:</b> <b>{max(0, daily_limit - new_spins)} / {daily_limit}</b>"
    )
    kb_rows = []
    if new_spins < daily_limit:
        kb_rows.append([btn(tr('btn_spin_now', lang), callback_data="execute_lucky_spin")])
    kb_rows.append([btn(tr('btn_back', lang), callback_data="back_main")])
    await safe_edit_message(call, text, InlineKeyboardMarkup(inline_keyboard=kb_rows))


@dp.callback_query(F.data == "menu_refer")
async def menu_refer(call: CallbackQuery):
    await call.answer()
    user_id = call.from_user.id
    lang = get_user_lang(user_id)
    if get_setting("referral_status", "ON") != "ON":
        return await call.answer("Referral system is currently disabled.", show_alert=True)

    u = db_query("SELECT referrals_count, referral_earnings FROM users WHERE user_id=?", (user_id,), fetchone=True, commit=False)
    ref_count = safe_int(u[0], 0) if u else 0
    ref_earn = safe_float(u[1], 0.0) if u else 0.0
    bonus = safe_float(get_setting("referral_bonus", "5.0"), 5.0)
    comm_rate = safe_float(get_setting("referral_commission_rate", "5.0"), 5.0)
    comm_on = get_setting("referral_commission_status", "ON").upper() == "ON"

    bot_uname = await resolve_bot_username()
    ref_link = f"https://t.me/{bot_uname}?start=ref_{user_id}"

    comm_line = (
        f"{get_emoji('check_icon')} <b>Purchase Commission:</b> <b>{comm_rate:.1f}%</b> on every order"
        if comm_on
        else f"{get_emoji('info_icon')} <b>Purchase Commission:</b> OFF"
    )

    text = (
        f"{get_emoji('referral')} {tr('refer_title', lang)} {get_emoji('referral')}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"{tr('refer_desc', lang)}\n\n"
        f"{get_emoji('money_icon')} <b>Per Referral Signup Bonus:</b> <b>{fmt_curr(bonus)}</b>\n"
        f"{comm_line}\n"
        f"{get_emoji('profile')} <b>Total Invited Friends:</b> <b>{ref_count}</b>\n"
        f"{get_emoji('wallet')} <b>Total Referral Earnings:</b> <b>{fmt_curr(ref_earn)}</b>\n\n"
        f"{get_emoji('point_down')} <b>Your Referral Link:</b>\n<code>{ref_link}</code>"
    )
    share_text = "Join PG PANEL STORE for instant panel keys!"
    share_url = f"https://t.me/share/url?url={quote(ref_link)}&text={quote(share_text)}"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn(tr('btn_share_link', lang), url=share_url)],
        [btn(tr('btn_back', lang), callback_data="back_main")]
    ])
    await safe_edit_message(call, text, kb)


# ==============================================================================
# 11–12. ADD BALANCE (UPI + USD) & SGVIP PAYMENT FLOW
# ==============================================================================
@dp.callback_query(F.data == "menu_add_balance")
async def select_gateway_menu(call: CallbackQuery):
    await call.answer()
    lang = get_user_lang(call.from_user.id)
    text = get_ui_text("add_balance_menu", lang=lang)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn(tr('btn_upi_pay', lang), callback_data="gateway_inr")],
        [btn(tr('btn_usd_pay', lang), callback_data="gateway_usd")],
        [btn(tr('btn_back', lang), callback_data="back_main")]
    ])
    await safe_edit_message(call, text, kb)


@dp.callback_query(F.data == "gateway_usd")
async def add_balance_usd(call: CallbackQuery, state: FSMContext):
    await call.answer()
    await state.clear()
    lang = get_user_lang(call.from_user.id)
    rate = get_usd_rate()
    binance_id = get_binance_id()
    text = (
        f"{get_emoji('language')} {tr('usd_menu_title', lang)} {get_emoji('money_icon')}\n\n"
        f"{tr('usd_menu_select', lang)}\n"
        f"{get_emoji('info_icon')} {tr('usd_rate_line', lang, rate=rate)}\n"
        f"{get_emoji('add_balance')} <b>Binance ID:</b> <code>{html.escape(binance_id)}</code>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("$5", callback_data="usdpay_5"), btn("$10", callback_data="usdpay_10")],
        [btn("$25", callback_data="usdpay_25"), btn("$50", callback_data="usdpay_50")],
        [btn("$100", callback_data="usdpay_100"), btn(tr('btn_custom_usd', lang), callback_data="custom_usd_keypad")],
        [btn(tr('btn_back', lang), callback_data="menu_add_balance")]
    ])
    await safe_edit_message(call, text, kb)


@dp.callback_query(F.data == "custom_usd_keypad")
async def show_custom_usd_keypad(call: CallbackQuery, state: FSMContext):
    await call.answer()
    await state.set_state(UserStates.custom_usd_input)
    await state.update_data(usd_str="0")
    await show_usd_keypad(call.message, "0", get_user_lang(call.from_user.id))


async def show_usd_keypad(message: Message, usd_str: str = "0", lang: str = "en"):
    approx_inr = safe_float(usd_str, 0.0) * get_usd_rate()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("1", callback_data="ukp_1"), btn("2", callback_data="ukp_2"), btn("3", callback_data="ukp_3")],
        [btn("4", callback_data="ukp_4"), btn("5", callback_data="ukp_5"), btn("6", callback_data="ukp_6")],
        [btn("7", callback_data="ukp_7"), btn("8", callback_data="ukp_8"), btn("9", callback_data="ukp_9")],
        [btn("⌫", callback_data="ukp_backspace"), btn("0", callback_data="ukp_0"), btn("C", callback_data="ukp_clear")],
        [btn(f"Confirm ${usd_str}", callback_data="ukp_confirm")],
        [btn(tr('btn_back', lang), callback_data="gateway_usd")]
    ])
    await message.edit_text(
        f"{get_emoji('money_icon')} <b>USD:</b> <b>${usd_str}</b>\n"
        f"{get_emoji('wallet')} <b>{fmt_curr(approx_inr)}</b>",
        reply_markup=kb,
        parse_mode='HTML'
    )


@dp.callback_query(F.data.startswith("ukp_"), UserStates.custom_usd_input)
async def usd_keypad_handler(call: CallbackQuery, state: FSMContext):
    lang = get_user_lang(call.from_user.id)
    data = await state.get_data()
    usd_str = data.get("usd_str", "0")
    action = call.data.split("_")[1]
    if action == "confirm":
        if usd_str == "0":
            return await call.answer("Amount cannot be zero.", show_alert=True)
        amount = float(usd_str)
        if amount < 1:
            return await call.answer("Minimum USD deposit is $1.", show_alert=True)
        await call.answer()
        await start_usd_verification_prompt(call.from_user.id, amount, state, call)
        return
    if action == "backspace":
        usd_str = usd_str[:-1] if len(usd_str) > 1 else "0"
    elif action == "clear":
        usd_str = "0"
    else:
        usd_str = action if usd_str == "0" else (usd_str + action)[:5]
    await state.update_data(usd_str=usd_str)
    await show_usd_keypad(call.message, usd_str, lang)
    await call.answer()


@dp.callback_query(F.data.startswith("usdpay_"))
async def process_usd_payment_callback(call: CallbackQuery, state: FSMContext):
    usd_amount = float(call.data.split("_")[1])
    await call.answer()
    await start_usd_verification_prompt(call.from_user.id, usd_amount, state, call)


@dp.callback_query(F.data == "gateway_inr")
async def add_balance_inr(call: CallbackQuery):
    await call.answer()
    lang = get_user_lang(call.from_user.id)
    text = f"{get_emoji('upi')} <b>UPI</b> {get_emoji('money_icon')}"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("₹50", callback_data="pay_50"), btn("₹100", callback_data="pay_100")],
        [btn("₹200", callback_data="pay_200"), btn("₹500", callback_data="pay_500")],
        [btn("₹1000", callback_data="pay_1000"), btn("₹2000", callback_data="pay_2000")],
        [btn(tr('btn_custom_inr', lang), callback_data="custom_deposit_keypad")],
        [btn(tr('btn_back', lang), callback_data="menu_add_balance")]
    ])
    await safe_edit_message(call, text, kb)


@dp.callback_query(F.data == "custom_deposit_keypad")
async def show_custom_keypad(call: CallbackQuery, state: FSMContext):
    await call.answer()
    await state.set_state(UserStates.custom_amount_input)
    await state.update_data(amount_str="0")
    await show_keypad(call.message, "0", get_user_lang(call.from_user.id))


async def show_keypad(message: Message, amount_str: str = "0", lang: str = "en"):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("1", callback_data="kp_1"), btn("2", callback_data="kp_2"), btn("3", callback_data="kp_3")],
        [btn("4", callback_data="kp_4"), btn("5", callback_data="kp_5"), btn("6", callback_data="kp_6")],
        [btn("7", callback_data="kp_7"), btn("8", callback_data="kp_8"), btn("9", callback_data="kp_9")],
        [btn("⌫", callback_data="kp_backspace"), btn("0", callback_data="kp_0"), btn("C", callback_data="kp_clear")],
        [btn(f"Confirm ₹{amount_str}", callback_data="kp_confirm")],
        [btn(tr('btn_back', lang), callback_data="gateway_inr")]
    ])
    await message.edit_text(f"{get_emoji('money_icon')} <b>₹{amount_str}</b>", reply_markup=kb, parse_mode='HTML')


@dp.callback_query(F.data.startswith("kp_"), UserStates.custom_amount_input)
async def keypad_handler(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    amount_str = data.get("amount_str", "0")
    action = call.data.split("_")[1]
    if action == "confirm":
        if amount_str == "0":
            return await call.answer("Amount cannot be zero.", show_alert=True)
        amount = float(amount_str)
        if amount < 1:
            return await call.answer("Minimum deposit is ₹1.", show_alert=True)
        await call.answer()
        await state.clear()
        await call.message.edit_text(f"{get_emoji('info_icon')} <b>Creating Payment Order...</b>", parse_mode='HTML')
        await generate_sgvip_order(call.from_user.id, amount, call.message)
        return
    if action == "backspace":
        amount_str = amount_str[:-1] if len(amount_str) > 1 else "0"
    elif action == "clear":
        amount_str = "0"
    else:
        amount_str = action if amount_str == "0" else (amount_str + action)[:6]
    await state.update_data(amount_str=amount_str)
    await show_keypad(call.message, amount_str, get_user_lang(call.from_user.id))
    await call.answer()


@dp.callback_query(F.data.startswith("pay_"))
async def process_sgvip_payment_callback(call: CallbackQuery):
    await call.answer()
    inr_amount = float(call.data.split("_")[1])
    await call.message.edit_text(f"{get_emoji('info_icon')} <b>Creating Payment Order...</b>", parse_mode='HTML')
    await generate_sgvip_order(call.from_user.id, inr_amount, call.message)


async def generate_sgvip_order(user_id: int, inr_amount: float, message_obj: Message) -> None:
    lang = get_user_lang(user_id)
    token = get_setting("sgvip_token", "")
    if not token:
        return await message_obj.edit_text(f"{get_emoji('info_icon')} Payment Gateway offline.", reply_markup=back_kb("gateway_inr", lang), parse_mode='HTML')

    current_time = int(time.time())
    order_id = f"SGVIP{user_id}{current_time}"
    user_row = db_query("SELECT phone FROM users WHERE user_id=?", (user_id,), fetchone=True, commit=False)
    mobile = user_row[0] if user_row and user_row[0] else "9999999999"

    result = await create_sgvip_order(user_id, inr_amount, order_id, mobile)
    status_ok = result.get("status")
    if status_ok is not True and str(status_ok).lower() not in ("true", "success"):
        return await message_obj.edit_text(f"{get_emoji('shield_icon')} {html.escape(str(result.get('message', 'Unknown error')))}", reply_markup=back_kb("gateway_inr", lang), parse_mode='HTML')

    data = result.get("result", {}) or {}
    payment_url = data.get("payment_url")
    gateway_order_id = str(data.get("orderId", order_id))
    if not payment_url:
        return await message_obj.edit_text(f"{get_emoji('shield_icon')} Payment link not generated.", reply_markup=back_kb("gateway_inr", lang), parse_mode='HTML')

    expires_timestamp = int(time.time() + SGVIP_ORDER_TIMEOUT_MINUTES * 60)
    expires_at_str = (datetime.now() + timedelta(minutes=SGVIP_ORDER_TIMEOUT_MINUTES)).strftime("%d-%m-%Y %H:%M:%S")
    created_at = datetime.now().strftime("%d-%m-%Y %H:%M:%S")

    db_query(
        "INSERT INTO transactions (order_id, user_id, amount_inr, status, timestamp, qr_url, upi_id, expires_at) VALUES (?, ?, ?, 'pending', ?, ?, ?, ?)",
        (order_id, user_id, inr_amount, current_time, payment_url, gateway_order_id, expires_timestamp)
    )

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn(tr('btn_pay_now', lang), url=payment_url)],
        [btn(tr('btn_verify_payment', lang), callback_data=f"verify_{order_id}")],
        [btn(tr('btn_cancel_txn', lang), callback_data="menu_add_balance")]
    ])
    text = (
        f"{get_emoji('upi')} <b>PAYMENT ORDER CREATED</b>\n\n"
        f"{get_emoji('money_icon')} <b>Amount:</b> {fmt_curr(inr_amount)}\n"
        f"{get_emoji('grid_id')} <b>Order ID:</b> <code>{order_id}</code>\n"
        f"{get_emoji('info_icon')} <b>Expires:</b> {expires_at_str}\n"
        f"{get_emoji('joined_grid')} <b>Created:</b> {created_at}"
    )
    await message_obj.edit_text(text, reply_markup=kb, parse_mode='HTML')


@dp.callback_query(F.data.startswith("verify_"))
async def manual_verify_callback(call: CallbackQuery):
    order_id = call.data.split("_", 1)[1]
    await run_payment_verification(call.from_user.id, order_id, call)


# ==============================================================================
# 14. SHOP & PURCHASE (ALL PANELS IN ONE MENU + DURATION/PRICE VIEW)
# ==============================================================================
def _get_all_panels_summary() -> List[Tuple[str, int, int, float, float]]:
    rows = db_query(
        "SELECT id, category, panel_name, name, price_inr, reseller_price, stock, product_pid, duration_string "
        "FROM products WHERE is_active=1 ORDER BY panel_name ASC, name ASC, id ASC",
        fetchall=True, commit=False
    ) or []

    grouped: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        _, _, panel_name, pkg_name, price_inr, reseller_price, stock, product_pid, duration_string = r
        folder_name, _ = _canonical_panel_folder(panel_name or "", pkg_name or "", duration_string or "")
        folder_key = re.sub(r"[^a-z0-9]", "", folder_name.lower()) or folder_name.lower()

        price_val = safe_float(price_inr, 0.0)
        res_val = safe_float(reseller_price, price_val)
        stock_val = safe_int(stock, 0)
        api_ready = 1 if product_api_ready(product_pid, duration_string) else 0

        if folder_key not in grouped:
            grouped[folder_key] = {
                "label": folder_name,
                "count": 0,
                "stock": 0,
                "api_ready": 0,
                "min_price": price_val,
                "min_res_price": res_val,
            }
        entry = grouped[folder_key]
        entry["count"] += 1
        entry["stock"] += stock_val
        entry["api_ready"] += api_ready
        if price_val > 0 and (entry["min_price"] <= 0 or price_val < entry["min_price"]):
            entry["min_price"] = price_val
        if res_val > 0 and (entry["min_res_price"] <= 0 or res_val < entry["min_res_price"]):
            entry["min_res_price"] = res_val

    result = []
    for k in sorted(grouped.keys()):
        e = grouped[k]
        result.append((e["label"], e["count"], e["stock"] + e["api_ready"], e["min_price"], e["min_res_price"]))
    return result


@dp.callback_query(F.data == "menu_shop")
@dp.callback_query(F.data.startswith("shop_page_"))
async def view_shop_panels(call: CallbackQuery):
    await call.answer()
    lang = get_user_lang(call.from_user.id)
    panels = _get_all_panels_summary()
    if not panels:
        kb = InlineKeyboardMarkup(inline_keyboard=[[btn(tr('btn_back', lang), callback_data="back_main")]])
        await safe_edit_message(
            call,
            f"{get_emoji('product_store')} <b>OFFICIAL PRODUCT STORE</b>\n\nNo active panels available right now.",
            kb
        )
        return

    text = (
        f"{get_emoji('product_store')} <b>OFFICIAL PRODUCT STORE</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"Select any panel folder below to view all "
        f"<b>durations</b> and <b>prices</b> together:\n\n"
        f"<b>Total Panels:</b> {len(panels)}"
    )

    kb_rows: List[List[InlineKeyboardButton]] = []
    row: List[InlineKeyboardButton] = []
    for panel_name, pkg_count, avail_flag, min_price, _ in panels:
        short_label = panel_name if len(panel_name) <= 22 else (panel_name[:20] + "..")
        row.append(btn(short_label, callback_data=make_cb("pnl_", panel_name)))
        if len(row) == 2:
            kb_rows.append(row)
            row = []
    if row:
        kb_rows.append(row)

    kb_rows.append([btn(tr('btn_back', lang), callback_data="back_main")])
    await safe_edit_message(call, text, InlineKeyboardMarkup(inline_keyboard=kb_rows))


@dp.callback_query(F.data.startswith("cat_"))
async def view_panel_names(call: CallbackQuery):
    await view_shop_panels(call)


@dp.callback_query(F.data.startswith("pnl_"))
async def view_products_for_panel(call: CallbackQuery):
    await call.answer()
    raw_sel = resolve_cb(call.data, "pnl_")
    panel_name = raw_sel.split("|||", 1)[1] if "|||" in raw_sel else raw_sel

    target_folder, _ = _canonical_panel_folder(panel_name)
    target_key = re.sub(r"[^a-z0-9]", "", target_folder.lower()) or target_folder.lower()

    all_rows = db_query(
        "SELECT id, name, price_inr, stock, reseller_price, validity, device_limit, product_pid, duration_string, apk_link, category, panel_name "
        "FROM products WHERE is_active=1 ORDER BY price_inr ASC, id ASC",
        fetchall=True, commit=False
    ) or []

    matched_prods: List[Tuple] = []
    for r in all_rows:
        row_folder, _ = _canonical_panel_folder(r[11] or "", r[1] or "", r[8] or r[5] or "")
        row_key = re.sub(r"[^a-z0-9]", "", row_folder.lower()) or row_folder.lower()
        if row_key == target_key or (r[11] or "").strip().lower() == panel_name.strip().lower():
            matched_prods.append(r[:11])

    if not matched_prods:
        lang = get_user_lang(call.from_user.id)
        kb = InlineKeyboardMarkup(inline_keyboard=[[btn(tr('btn_back', lang), callback_data="menu_shop")]])
        await safe_edit_message(call, "No active plans found for this panel.", kb)
        return

    await show_products_for_panel(call, matched_prods, target_folder)


async def show_products_for_panel(call: CallbackQuery, prods: List[Tuple], header: str):
    is_reseller = get_user_meta(call.from_user.id)["is_reseller"]
    lang = get_user_lang(call.from_user.id)

    def _sort_item(p: Tuple):
        _, pkg_name, _, _, _, validity, _, _, duration_string, _, _ = p
        _, clean_dur = _canonical_panel_folder(header, pkg_name or "", duration_string or validity or "")
        return _duration_sort_key(clean_dur)

    prods_sorted = sorted(prods, key=_sort_item)

    text_lines = [f"{get_emoji('product_store')} <b>{html.escape(header.upper())}</b>", ""]
    if is_reseller:
        text_lines.append(f"{get_emoji('reseller')} <b>Reseller pricing applied</b>\n")
    text_lines.append(f"Select your plan {get_emoji('point_down')}")
    text = "\n".join(text_lines)

    kb_rows: List[List[InlineKeyboardButton]] = []
    for p in prods_sorted:
        prod_id, package_name, normal_price, stock, reseller_price, validity, device, product_pid, duration_string, apk_link, category = p
        stock = safe_int(stock, 0)
        normal_price = safe_float(normal_price, 0.0)
        reseller_price = safe_float(reseller_price, normal_price)
        display_price = reseller_price if is_reseller else normal_price
        api_ready = product_api_ready(product_pid, duration_string)

        _, duration_label = _canonical_panel_folder(header, package_name or "", duration_string or validity or "")
        price_str = f"₹{int(display_price)}" if display_price == int(display_price) else f"₹{display_price:,.2f}"

        if stock > 0 or api_ready:
            kb_rows.append([btn(f"{duration_label} - {price_str}", callback_data=f"buy_{prod_id}")])
        else:
            kb_rows.append([btn(f"{duration_label} - Sold Out", callback_data="ignore_stock_click")])

    kb_rows.append([btn(tr('btn_back', lang), callback_data="menu_shop")])
    await safe_edit_message(call, text, InlineKeyboardMarkup(inline_keyboard=kb_rows))


@dp.callback_query(F.data == "ignore_stock_click")
async def ignore_stock_click(call: CallbackQuery):
    await call.answer("Out of Stock!", show_alert=True)


@dp.callback_query(F.data.startswith("buy_"))
async def process_buy(call: CallbackQuery, state: FSMContext):
    lang = get_user_lang(call.from_user.id)
    raw_id = call.data.split("_", 1)[1]
    if not raw_id.isdigit():
        return await call.answer("Invalid product ID!", show_alert=True)
    prod_id = int(raw_id)

    prod = db_query("SELECT name, price_inr, stock, apk_link, validity, device_limit, category, reseller_price, panel_name, key_type FROM products WHERE id=?", (prod_id,), fetchone=True, commit=False)
    user = db_query("SELECT balance, is_reseller, total_saved FROM users WHERE user_id=?", (call.from_user.id,), fetchone=True, commit=False)
    if not prod:
        return await call.answer("Item not found!", show_alert=True)
    if not user:
        return await call.answer("Profile not found. Send /start.", show_alert=True)

    normal_price = safe_float(prod[1])
    reseller_price = safe_float(prod[7], normal_price)
    is_reseller = bool(user[1])
    final_price = reseller_price if is_reseller else normal_price

    if user[0] < final_price:
        return await call.answer(f"Insufficient Balance! Need {fmt_curr(final_price)}.", show_alert=True)

    if str(prod[9] or "V2").upper() == "V1":
        await call.answer()
        await state.update_data(pending_buy_prod=prod_id)
        await state.set_state(UserStates.wait_for_android_id)
        await safe_edit_message(
            call,
            f"{get_emoji('info_icon')} <b>Device-Lock Product</b>\nSend your <b>Android ID</b> (or type <code>skip</code>):",
            back_kb("menu_shop", lang)
        )
        return

    await call.answer()
    await state.clear()
    await finalize_purchase(call.message, call.from_user.id, prod_id, android_id=None)


@dp.message(UserStates.wait_for_android_id)
async def process_android_id(m: Message, state: FSMContext):
    data = await state.get_data()
    prod_id = data.get("pending_buy_prod")
    await state.clear()
    if not prod_id:
        return await m.answer("Session expired.", reply_markup=main_menu_kb(m.from_user.id, get_user_lang(m.from_user.id)), parse_mode='HTML')
    android_id = None if (m.text or "").strip().lower() == "skip" else (m.text or "").strip()
    await finalize_purchase(m, m.from_user.id, prod_id, android_id=android_id)


async def _send_or_edit_message(target_message: Message, text: str, **kwargs) -> None:
    if target_message.from_user and target_message.from_user.is_bot:
        try:
            await target_message.edit_text(text, **kwargs)
        except Exception as e:
            if "message is not modified" in str(e).lower():
                return
            await target_message.answer(text, **kwargs)
    else:
        await target_message.answer(text, **kwargs)


async def finalize_purchase(target_message: Message, user_id: int, prod_id: int, android_id: Optional[str] = None):
    lang = get_user_lang(user_id)
    prod = db_query("SELECT name, price_inr, stock, apk_link, validity, device_limit, category, reseller_price, panel_name, key_type, duration_string FROM products WHERE id=?", (prod_id,), fetchone=True, commit=False)
    user = db_query("SELECT balance, is_reseller, total_saved FROM users WHERE user_id=?", (user_id,), fetchone=True, commit=False)
    if not prod or not user:
        return await _send_or_edit_message(target_message, "Product/User not found.", reply_markup=back_kb("menu_shop", lang), parse_mode='HTML')

    normal_price = safe_float(prod[1])
    reseller_price = safe_float(prod[7], normal_price)
    is_reseller = bool(user[1])
    final_price = reseller_price if is_reseller else normal_price
    savings = max(0.0, normal_price - final_price)

    if user[0] < final_price:
        return await _send_or_edit_message(target_message, f"{get_emoji('shield_icon')} <b>Insufficient Balance!</b> Need {fmt_curr(final_price)}.", reply_markup=back_kb("menu_shop", lang), parse_mode='HTML')

    result = await fulfill_keys(prod_id, 1, android_id=android_id)
    if not result.get("success"):
        return await _send_or_edit_message(
            target_message,
            f"{get_emoji('shield_icon')} <b>Stock unavailable.</b>\n{html.escape(str(result.get('error')))}\n{get_emoji('support')} {ADMIN_CONTACT}",
            reply_markup=back_kb("menu_shop", lang), parse_mode='HTML'
        )

    delivered_key = "\n".join(result["keys"])
    source = result.get("source", "LOCAL")
    panel_label, duration_label = _canonical_panel_folder(prod[8] or prod[6] or "", prod[0] or "", prod[10] or prod[4] or "")
    product_full_name = f"{panel_label} - {prod[0]} ({duration_label})"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    comm_info: Optional[Dict[str, Any]] = None
    async with _DB_LOCK:
        conn = _connect_db()
        try:
            c = conn.cursor()
            c.execute("BEGIN IMMEDIATE")
            c.execute(
                "UPDATE users SET balance = balance - ?, spent = spent + ?, orders_count = orders_count + 1, total_saved = total_saved + ? WHERE user_id=?",
                (final_price, final_price, savings, user_id)
            )
            c.execute(
                "INSERT INTO orders (user_id, product_name, price_paid, delivered_key, purchase_date, source, api_order_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (user_id, product_full_name, final_price, delivered_key, now_str, source, result.get("api_order_id", ""))
            )
            order_id = safe_int(c.lastrowid, 0)
            comm_info = _credit_referral_commission_in_tx(
                c=c,
                buyer_id=user_id,
                order_id=order_id,
                paid_amount=final_price,
                now_str=now_str,
            )
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Order finalize error: {e}")
        finally:
            conn.close()

    invalidate_user_cache(user_id)
    if comm_info:
        invalidate_user_cache(comm_info["referrer_id"])

    asyncio.create_task(send_advanced_notification(user_id, "ORDER", final_price, product=product_full_name, key=delivered_key))

    if comm_info:
        async def _notify_referrer():
            try:
                await bot.send_message(
                    comm_info["referrer_id"],
                    (
                        f"{get_emoji('check_icon')} <b>REFERRAL COMMISSION RECEIVED!</b>\n"
                        f"Your referral bought <b>{html.escape(product_full_name)}</b>\n"
                        f"<b>Commission ({comm_info['rate']:.1f}%):</b> +{fmt_curr(comm_info['commission'])}"
                    ),
                    parse_mode='HTML'
                )
            except Exception:
                pass
        asyncio.create_task(_notify_referrer())

    msg = (
        f"{get_emoji('check_icon')} <b>PURCHASE SUCCESSFUL!</b>\n━━━━━━━━━━━━━━━━━━\n"
        f"{get_emoji('product_store')} <b>Panel:</b> {html.escape(str(panel_label))}\n"
        f"{get_emoji('info_icon')} <b>Package:</b> {html.escape(str(prod[0]))}\n"
        f"{get_emoji('joined_grid')} <b>Duration:</b> {html.escape(str(duration_label))}\n"
        f"{get_emoji('money_icon')} <b>Paid:</b> {fmt_curr(final_price)}\n"
        f"{get_emoji('redeem_icon')} <b>Key:</b>\n<code>{html.escape(delivered_key)}</code>"
    )
    if prod[3] and prod[3].startswith("http"):
        msg += f"\n{get_emoji('tutorial')} <b>APK:</b> <a href='{html.escape(prod[3])}'>Download Here</a>"
    await _send_or_edit_message(target_message, msg, reply_markup=back_kb("menu_shop", lang), disable_web_page_preview=True, parse_mode='HTML')


# ==============================================================================
# 15. USER DASHBOARD, PROFILE, TICKETS, TUTORIALS
# ==============================================================================
@dp.callback_query(F.data == "menu_reseller_dash")
async def reseller_dashboard(call: CallbackQuery):
    await call.answer()
    lang = get_user_lang(call.from_user.id)
    u = db_query("SELECT balance, is_reseller, reseller_since, total_saved FROM users WHERE user_id=?", (call.from_user.id,), fetchone=True, commit=False)
    system_status = get_setting("reseller_system_status", "ON")
    setup_fee = safe_float(get_setting("reseller_setup_fee", "200.0"))
    min_balance = safe_float(get_setting("reseller_min_balance", "500.0"))

    if u and u[1]:
        text = f"{get_emoji('reseller')} <b>RESELLER DASHBOARD</b>\n\n{get_emoji('check_icon')} Active\n{get_emoji('joined_grid')} Since: {u[2]}\n{get_emoji('money_icon')} Saved: {fmt_curr(safe_float(u[3]))}"
        await safe_edit_message(call, text, back_kb("back_main", lang))
        return
    if system_status == "OFF":
        return await call.answer("Reseller registration is OFF.", show_alert=True)

    bal = safe_float(u[0]) if u else 0.0
    text = f"{get_emoji('reseller')} <b>RESELLER VIP</b>\n\nMin Balance: <b>{fmt_curr(min_balance)}</b>\nSetup Fee: <b>{fmt_curr(setup_fee)}</b>\n{get_emoji('wallet')} {fmt_curr(bal)}"
    kb_rows = []
    if bal >= min_balance:
        kb_rows.append([btn(f"Upgrade ({fmt_curr(setup_fee)})", callback_data="execute_reseller_upgrade")])
    else:
        kb_rows.append([btn(tr('btn_add_balance', lang), callback_data="menu_add_balance")])
    kb_rows.append([btn(tr('btn_back', lang), callback_data="back_main")])
    await safe_edit_message(call, text, InlineKeyboardMarkup(inline_keyboard=kb_rows))


@dp.callback_query(F.data == "execute_reseller_upgrade")
async def execute_reseller_upgrade(call: CallbackQuery):
    setup_fee = safe_float(get_setting("reseller_setup_fee", "200.0"))
    min_balance = safe_float(get_setting("reseller_min_balance", "500.0"))
    u = db_query("SELECT balance, is_reseller FROM users WHERE user_id=?", (call.from_user.id,), fetchone=True, commit=False)
    if not u or u[1]:
        return await call.answer("Already Reseller!", show_alert=True)
    if u[0] < min_balance:
        return await call.answer("Insufficient balance!", show_alert=True)
    db_query("UPDATE users SET balance=?, is_reseller=1, reseller_since=?, account_type='Reseller' WHERE user_id=?", (u[0] - setup_fee, datetime.now().strftime("%Y-%m-%d"), call.from_user.id))
    invalidate_user_cache(call.from_user.id)
    await call.answer("Reseller Activated!", show_alert=True)
    await reseller_dashboard(call)


@dp.callback_query(F.data == "menu_profile")
async def show_profile(call: CallbackQuery):
    await call.answer()
    lang = get_user_lang(call.from_user.id)
    u = db_query("SELECT user_id, first_name, account_type, balance, orders_count, spent, joined_date, is_reseller, reseller_since, total_saved, referrals_count, referral_earnings FROM users WHERE user_id=?", (call.from_user.id,), fetchone=True, commit=False)
    if not u:
        return await call.answer("Profile not found.", show_alert=True)
    type_str = f"{get_emoji('reseller')} Reseller" if u[7] else f"{get_emoji('regular_user')} Regular"
    orders = db_query("SELECT product_name, delivered_key FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 10", (call.from_user.id,), fetchall=True, commit=False) or []
    hist_lines = "\n".join([f"{get_emoji('redeem_icon')} <b>{html.escape(str(o[0]))}</b>: <code>{html.escape(str(o[1]))}</code>" for o in orders]) if orders else f"{get_emoji('info_icon')} <i>No purchases yet.</i>"

    text = (
        f"{get_emoji('grid_id')} <b>ID:</b> <code>{u[0]}</code>\n"
        f"{get_emoji('name')} <b>Name:</b> {html.escape(str(u[1]))}\n"
        f"{get_emoji('account_level')} <b>Level:</b> {type_str}\n"
        f"{get_emoji('language')} <b>Language:</b> {SUPPORTED_LANGUAGES.get(lang, lang)}\n"
        f"{get_emoji('wallet')} <b>Balance:</b> {fmt_curr(safe_float(u[3]))}\n"
        f"{get_emoji('total_orders')} <b>Orders:</b> {u[4]} | {get_emoji('total_spent')} <b>Spent:</b> {fmt_curr(safe_float(u[5]))}\n"
        f"{get_emoji('referral')} <b>Referrals:</b> {safe_int(u[10], 0)} ({fmt_curr(safe_float(u[11], 0.0))})\n"
        f"{get_emoji('joined_grid')} <b>Joined:</b> {u[6]}\n\n"
        f"{get_emoji('history')} <b>PURCHASE HISTORY</b>\n{hist_lines}"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn(tr('btn_redeem', lang), callback_data="redeem_coupon")],
        [btn(tr('btn_language', lang), callback_data="menu_language")],
        [btn(tr('btn_back', lang), callback_data="back_main")]
    ])
    await safe_edit_message(call, text, kb)


@dp.callback_query(F.data == "redeem_coupon")
async def redeem_coupon_start(call: CallbackQuery, state: FSMContext):
    await call.answer()
    lang = get_user_lang(call.from_user.id)
    await safe_edit_message(call, f"{get_emoji('redeem_icon')} <b>Promo Code:</b>", back_kb("menu_profile", lang))
    await state.set_state(UserStates.wait_for_redeem)


@dp.message(UserStates.wait_for_redeem)
async def process_redeem(m: Message, state: FSMContext):
    lang = get_user_lang(m.from_user.id)
    code = (m.text or "").strip().upper()
    user_id = m.from_user.id
    if db_query("SELECT * FROM redeemed WHERE user_id=? AND code=?", (user_id, code), fetchone=True, commit=False):
        await m.answer(f"{get_emoji('info_icon')} Already redeemed!", reply_markup=main_menu_kb(user_id, lang), parse_mode='HTML')
        await state.clear()
        return
    coupon = db_query("SELECT amount, uses_left FROM coupons WHERE code=?", (code,), fetchone=True, commit=False)
    if not coupon or coupon[1] <= 0:
        await m.answer(f"{get_emoji('shield_icon')} Invalid or expired code!", reply_markup=main_menu_kb(user_id, lang), parse_mode='HTML')
    else:
        db_query("UPDATE users SET balance = balance + ? WHERE user_id=?", (coupon[0], user_id))
        invalidate_user_cache(user_id)
        db_query("UPDATE coupons SET uses_left = uses_left - 1 WHERE code=?", (code,))
        db_query("INSERT INTO redeemed (user_id, code) VALUES (?, ?)", (user_id, code))
        await m.answer(f"{get_emoji('check_icon')} Added {fmt_curr(coupon[0])}!", reply_markup=main_menu_kb(user_id, lang), parse_mode='HTML')
    await state.clear()


@dp.callback_query(F.data == "menu_how_to")
async def tutorial_system(call: CallbackQuery):
    await call.answer()
    lang = get_user_lang(call.from_user.id)
    video_link = get_setting("how_to_video", "None")
    text = (
        f"{get_emoji('tutorial')} <b><u>TUTORIALS & GUIDE</u></b>\n\n"
        f"{get_emoji('add_balance')} 1. Add Balance\n"
        f"{get_emoji('product_store')} 2. Shop Now & Select Panel\n"
        f"{get_emoji('redeem_icon')} 3. Choose Duration & Get Instant Key"
    )
    kb_rows = []
    if video_link and video_link != "None":
        kb_rows.append([btn(tr('btn_watch_video', lang), url=video_link)])
    kb_rows.append([btn(tr('btn_back', lang), callback_data="back_main")])
    await safe_edit_message(call, text, InlineKeyboardMarkup(inline_keyboard=kb_rows))


@dp.callback_query(F.data == "menu_support")
async def support_center(call: CallbackQuery):
    await call.answer()
    lang = get_user_lang(call.from_user.id)
    telegram_link = get_setting("support_telegram", "https://t.me/YourSupport")
    whatsapp_link = get_setting("support_whatsapp", "https://wa.me/YourNumber")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn(tr('btn_contact_tg', lang), url=telegram_link)],
        [btn(tr('btn_contact_wa', lang), url=whatsapp_link)],
        [
            btn(tr('btn_open_ticket', lang), callback_data="open_ticket"),
            btn(tr('btn_my_tickets', lang), callback_data="my_tickets")
        ],
        [btn(tr('btn_back', lang), callback_data="back_main")]
    ])
    await safe_edit_message(call, f"{get_emoji('support')} <b>SUPPORT CENTER</b>", kb)


@dp.callback_query(F.data == "my_tickets")
async def view_my_tickets(call: CallbackQuery):
    await call.answer()
    lang = get_user_lang(call.from_user.id)
    tickets = db_query("SELECT id, message, status, created_at FROM tickets WHERE user_id=? ORDER BY id DESC LIMIT 5", (call.from_user.id,), fetchall=True, commit=False)
    if not tickets:
        return await safe_edit_message(call, f"{get_emoji('info_icon')} No tickets found.", back_kb("menu_support", lang))
    text = f"{get_emoji('history')} <b>TICKETS</b>\n\n" + "\n".join([f"{get_emoji('support')} #{t[0]} [{t[2]}] ({t[3]}): {html.escape(t[1][:80])}" for t in tickets])
    await safe_edit_message(call, text, back_kb("menu_support", lang))


@dp.callback_query(F.data == "open_ticket")
async def open_ticket_start(call: CallbackQuery, state: FSMContext):
    await call.answer()
    lang = get_user_lang(call.from_user.id)
    await safe_edit_message(call, f"{get_emoji('support')} <b>Message:</b>", back_kb("menu_support", lang))
    await state.set_state(UserStates.wait_for_ticket)


@dp.message(UserStates.wait_for_ticket)
async def process_ticket(m: Message, state: FSMContext):
    lang = get_user_lang(m.from_user.id)
    db_query("INSERT INTO tickets (user_id, message, created_at) VALUES (?, ?, ?)", (m.from_user.id, m.text, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    await m.answer(f"{get_emoji('check_icon')} Ticket submitted!", reply_markup=main_menu_kb(m.from_user.id, lang), parse_mode='HTML')
    try:
        await bot.send_message(ADMIN_ID, f"{get_emoji('support')} <b>NEW TICKET</b> from <code>{m.from_user.id}</code>:\n{html.escape(m.text or '')}", parse_mode='HTML')
    except Exception:
        pass
    await state.clear()


# ==============================================================================
# 18–24. ADMIN PANEL
# ==============================================================================
@dp.message(Command("set_ref_comm"))
async def cmd_set_ref_comm(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = (message.text or "").split()
    if len(parts) < 2:
        cur_rate = get_setting("referral_commission_rate", "5.0")
        cur_status = get_setting("referral_commission_status", "ON")
        return await message.answer(f"Usage: <code>/set_ref_comm 5.0 ON|OFF</code>\nCurrent: <b>{cur_rate}%</b> ({cur_status})")
    rate = safe_float(parts[1], -1.0)
    if rate < 0 or rate > 100:
        return await message.answer("Rate must be between 0 and 100.")
    set_setting("referral_commission_rate", str(round(rate, 2)))
    if len(parts) >= 3 and parts[2].upper() in ("ON", "OFF"):
        set_setting("referral_commission_status", parts[2].upper())
    await message.answer(f"Updated! Rate: <b>{rate}%</b>, Status: <b>{get_setting('referral_commission_status', 'ON')}</b>")


@dp.message(Command("admin"))
async def admin_panel(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await state.clear()
    await message.answer(
        f"{get_emoji('shield_icon')} <b>Admin Terminal</b>\n"
        f"{get_emoji('money_icon')} <b>USD Rate:</b> 1 USD = ₹{get_usd_rate():.2f}\n"
        f"{get_emoji('wallet')} <b>Binance ID:</b> <code>{html.escape(get_binance_id())}</code>",
        reply_markup=admin_kb(),
        parse_mode='HTML'
    )


@dp.callback_query(F.data == "admin_panel_back")
async def back_to_admin(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await state.clear()
    await safe_edit_message(
        call,
        f"{get_emoji('shield_icon')} <b>Admin Terminal</b>\n"
        f"{get_emoji('money_icon')} <b>USD Rate:</b> 1 USD = ₹{get_usd_rate():.2f}\n"
        f"{get_emoji('wallet')} <b>Binance ID:</b> <code>{html.escape(get_binance_id())}</code>",
        admin_kb()
    )


@dp.callback_query(F.data == "admin_toggle_lucky_sys")
async def toggle_lucky_sys(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    cur = get_setting("lucky_draw_status", "ON")
    set_setting("lucky_draw_status", "OFF" if cur == "ON" else "ON")
    await call.message.edit_reply_markup(reply_markup=admin_kb())


@dp.callback_query(F.data == "admin_toggle_refer_sys")
async def toggle_refer_sys(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    cur = get_setting("referral_status", "ON")
    set_setting("referral_status", "OFF" if cur == "ON" else "ON")
    await call.message.edit_reply_markup(reply_markup=admin_kb())


@dp.callback_query(F.data == "admin_lucky_draw_menu")
async def admin_lucky_draw_menu(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    rewards = db_query("SELECT amount FROM spin_rewards ORDER BY amount ASC", fetchall=True, commit=False) or []
    reward_str = ", ".join([fmt_curr(safe_float(r[0])) for r in rewards]) if rewards else "None"
    limit = get_setting("daily_spin_limit", "1")
    text = (
        f"{get_emoji('lucky_draw')} <b>LUCKY DRAW SETTINGS</b>\n━━━━━━━━━━━━━━━━━━\n"
        f"<b>Daily Spin Limit:</b> {limit} spin(s)/day\n"
        f"<b>Active Prizes:</b> {reward_str}"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("Edit Spin Prizes", callback_data="admin_edit_spin_prizes")],
        [btn("Edit Daily Spin Limit", callback_data="admin_edit_spin_limit")],
        [btn("Back to Admin", callback_data="admin_panel_back")]
    ])
    await safe_edit_message(call, text, kb)


@dp.callback_query(F.data == "admin_edit_spin_prizes")
async def admin_edit_spin_prizes(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await safe_edit_message(
        call,
        f"{get_emoji('lucky_draw')} <b>Edit Lucky Draw Prizes</b>\n\n"
        "Send comma-separated amounts in ₹ (e.g., <code>1, 2, 5, 10, 20</code>):",
        admin_back_kb()
    )
    await state.set_state(AdminStates.wait_for_spin_rewards)


@dp.message(AdminStates.wait_for_spin_rewards)
async def admin_save_spin_rewards(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    parts = [p.strip() for p in (m.text or "").split(",") if p.strip()]
    amounts = []
    for p in parts:
        try:
            val = float(p)
            if val > 0:
                amounts.append(val)
        except ValueError:
            pass
    if not amounts:
        return await m.answer("Please enter at least one valid positive number.", reply_markup=admin_back_kb(), parse_mode='HTML')
    db_query("DELETE FROM spin_rewards")
    for a in amounts:
        db_query("INSERT INTO spin_rewards (amount) VALUES (?)", (a,))
    await state.clear()
    await m.answer(f"{get_emoji('check_icon')} Lucky Draw prizes updated!", reply_markup=admin_kb(), parse_mode='HTML')


@dp.callback_query(F.data == "admin_edit_spin_limit")
async def admin_edit_spin_limit(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await safe_edit_message(
        call,
        f"{get_emoji('info_icon')} Enter daily spin limit per user (e.g., <code>1</code> or <code>3</code>):",
        admin_back_kb()
    )
    await state.set_state(AdminStates.wait_for_spin_limit)


@dp.message(AdminStates.wait_for_spin_limit)
async def admin_save_spin_limit(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    try:
        lim = int((m.text or "").strip())
        if lim < 1:
            return await m.answer("Limit must be at least 1.")
        set_setting("daily_spin_limit", str(lim))
        await state.clear()
        await m.answer(f"{get_emoji('check_icon')} Daily spin limit set to <b>{lim}</b>!", reply_markup=admin_kb(), parse_mode='HTML')
    except ValueError:
        await m.answer("Enter a valid integer.")


@dp.callback_query(F.data == "admin_referral_menu")
async def admin_referral_menu(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    bonus = safe_float(get_setting("referral_bonus", "5.0"), 5.0)
    comm_rate = safe_float(get_setting("referral_commission_rate", "5.0"), 5.0)
    comm_status = get_setting("referral_commission_status", "ON")
    row = db_query("SELECT COUNT(*), COALESCE(SUM(commission_amount), 0.0) FROM referral_commissions", fetchone=True, commit=False) or (0, 0.0)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("Edit Signup Bonus", callback_data="admin_edit_ref_bonus"), btn("Edit Purchase %", callback_data="admin_edit_ref_comm")],
        [btn(f"Commission: {comm_status}", callback_data="admin_toggle_ref_comm")],
        [btn("Back to Admin", callback_data="admin_panel_back")]
    ])
    await safe_edit_message(
        call,
        f"{get_emoji('referral')} <b>REFERRAL SETTINGS</b>\n━━━━━━━━━━━━━━━━━━\n"
        f"Signup Bonus: <b>{fmt_curr(bonus)}</b>\n"
        f"Purchase Commission: <b>{comm_rate:.1f}%</b> ({comm_status})\n"
        f"Total Paid: <b>{row[0]}</b> orders (<b>{fmt_curr(safe_float(row[1]))}</b>)",
        kb
    )


@dp.callback_query(F.data == "admin_edit_ref_bonus")
async def admin_edit_ref_bonus(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await safe_edit_message(call, "Enter new referral signup bonus in ₹:", admin_back_kb())
    await state.set_state(AdminStates.wait_for_referral_bonus)


@dp.callback_query(F.data == "admin_edit_ref_comm")
async def admin_edit_ref_comm(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await safe_edit_message(call, "Enter new purchase commission rate % (e.g. <code>5.0</code>):", admin_back_kb())
    await state.set_state(AdminStates.wait_for_referral_comm_rate)


@dp.callback_query(F.data == "admin_toggle_ref_comm")
async def admin_toggle_ref_comm(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    cur = get_setting("referral_commission_status", "ON")
    set_setting("referral_commission_status", "OFF" if cur == "ON" else "ON")
    await admin_referral_menu(call, state)


@dp.message(AdminStates.wait_for_referral_bonus)
async def admin_save_referral_bonus(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    try:
        val = float((m.text or "").strip())
        if val < 0:
            return await m.answer("Bonus cannot be negative.")
        set_setting("referral_bonus", str(round(val, 2)))
        await state.clear()
        await m.answer(f"{get_emoji('check_icon')} Referral bonus updated to <b>{fmt_curr(val)}</b>!", reply_markup=admin_kb(), parse_mode='HTML')
    except ValueError:
        await m.answer("Enter a valid number.")


@dp.message(AdminStates.wait_for_referral_comm_rate)
async def admin_save_referral_comm_rate(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    try:
        val = float((m.text or "").strip())
        if val < 0 or val > 100:
            return await m.answer("Rate must be between 0 and 100.")
        set_setting("referral_commission_rate", str(round(val, 2)))
        await state.clear()
        await m.answer(f"{get_emoji('check_icon')} Commission rate updated to <b>{val:.1f}%</b>!", reply_markup=admin_kb(), parse_mode='HTML')
    except ValueError:
        await m.answer("Enter a valid number.")


@dp.callback_query(F.data == "admin_edit_usd_rate")
async def admin_edit_usd_rate_start(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await safe_edit_message(
        call,
        f"{get_emoji('money_icon')} <b>Edit USD Rate</b>\n"
        f"Current Rate: <b>1 USD = ₹{get_usd_rate():.2f}</b>\n\n"
        f"Enter new INR value per 1 USD (e.g. <code>98.5</code>):",
        admin_back_kb()
    )
    await state.set_state(AdminStates.wait_for_usd_rate)


@dp.message(AdminStates.wait_for_usd_rate)
async def admin_save_usd_rate(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    try:
        rate = float((m.text or "").strip())
        if rate <= 0:
            return await m.answer(f"{get_emoji('shield_icon')} Rate must be greater than 0.", reply_markup=admin_back_kb(), parse_mode='HTML')
        set_setting("usd_rate", str(round(rate, 2)))
        await state.clear()
        await m.answer(
            f"{get_emoji('check_icon')} <b>USD Rate Updated!</b>\nNew Rate: <b>1 USD = ₹{rate:.2f}</b>",
            reply_markup=admin_kb(),
            parse_mode='HTML'
        )
    except ValueError:
        await m.answer(f"{get_emoji('shield_icon')} Enter a valid number (e.g. <code>97.5</code>).", reply_markup=admin_back_kb(), parse_mode='HTML')


@dp.callback_query(F.data == "admin_set_binance_id")
async def admin_set_binance_id_start(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await safe_edit_message(
        call,
        f"{get_emoji('wallet')} <b>Set / Edit Binance ID</b>\n"
        f"Current Binance ID: <code>{html.escape(get_binance_id())}</code>\n\n"
        f"Send your new <b>Binance Pay ID / Binance ID</b>:",
        admin_back_kb()
    )
    await state.set_state(AdminStates.wait_for_binance_id)


@dp.message(AdminStates.wait_for_binance_id)
async def admin_save_binance_id(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    bid = (m.text or "").strip()
    if len(bid) < 2:
        return await m.answer(f"{get_emoji('shield_icon')} Enter a valid Binance ID.", reply_markup=admin_back_kb(), parse_mode='HTML')
    set_setting("binance_id", bid)
    set_setting("binance_address", bid)
    await state.clear()
    await m.answer(
        f"{get_emoji('check_icon')} <b>Binance ID Saved!</b>\nActive Binance ID: <code>{html.escape(bid)}</code>",
        reply_markup=admin_kb(),
        parse_mode='HTML'
    )


@dp.callback_query(F.data == "admin_save_all_data")
async def admin_save_all_data(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer("Saving all data...", show_alert=False)
    try:
        _, json_path, counts = await asyncio.to_thread(save_all_data_snapshot)
        with open(json_path, "rb") as f:
            doc = BufferedInputFile(f.read(), filename=os.path.basename(json_path))
        summary = (
            f"{get_emoji('check_icon')} <b>ALL DATA SAVED!</b>\n"
            f"{get_emoji('profile')} Users: <b>{counts.get('users', 0)}</b>\n"
            f"{get_emoji('product_store')} Products: <b>{counts.get('products', 0)}</b>\n"
            f"{get_emoji('redeem_icon')} Keys: <b>{counts.get('product_keys', 0)}</b>\n"
            f"{get_emoji('history')} Orders: <b>{counts.get('orders', 0)}</b>\n"
            f"{get_emoji('wallet')} Transactions: <b>{counts.get('transactions', 0)}</b>"
        )
        await call.message.answer_document(document=doc, caption=summary, parse_mode='HTML')
    except Exception as e:
        logger.error(f"Save all data failed: {e}")
        await call.message.answer(f"Failed: <code>{html.escape(str(e))}</code>", reply_markup=admin_back_kb(), parse_mode='HTML')


@dp.callback_query(F.data == "admin_restore_data")
async def admin_restore_data_start(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await state.set_state(AdminStates.wait_for_restore_file)
    await safe_edit_message(
        call,
        f"{get_emoji('check_icon')} <b>RESTORE ALL DATA</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"{get_emoji('point_down')} Send the <b>Save All Data</b> backup file (<code>.json</code> or <code>.db</code>) as a document now.",
        admin_back_kb()
    )


@dp.message(AdminStates.wait_for_restore_file, F.document)
async def admin_process_restore_file(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    doc = message.document
    fname = doc.file_name or "backup.json"
    if not (fname.lower().endswith(".json") or fname.lower().endswith(".db")):
        return await message.answer(
            f"{get_emoji('shield_icon')} Please send a valid <code>.json</code> or <code>.db</code> backup file.",
            reply_markup=admin_back_kb(),
            parse_mode='HTML'
        )
    os.makedirs(BACKUP_DIR, exist_ok=True)
    temp_path = os.path.join(BACKUP_DIR, f"incoming_{int(time.time())}_{fname}")
    status_msg = await message.answer(f"{get_emoji('info_icon')} <b>Detecting & restoring data...</b>", parse_mode='HTML')
    try:
        tg_file = await bot.get_file(doc.file_id)
        await bot.download_file(tg_file.file_path, destination=temp_path)
        result = await asyncio.to_thread(restore_from_uploaded_file, temp_path, fname)
        st = result["stats"]
        await state.clear()
        report = (
            f"{get_emoji('check_icon')} <b>DATA RESTORED & MERGED!</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"{get_emoji('info_icon')} <b>Mode:</b> <code>{result['mode']}</code>\n"
            f"{get_emoji('profile')} <b>New Users Added:</b> <b>{st['users_added']}</b>\n"
            f"{get_emoji('wallet')} <b>Existing Users Merged:</b> <b>{st['users_merged']}</b>\n"
            f"{get_emoji('history')} <b>Orders Imported:</b> <b>{st['orders_imported']}</b>\n"
            f"{get_emoji('upi')} <b>Transactions Imported:</b> <b>{st['transactions_imported']}</b>\n"
            f"{get_emoji('product_store')} <b>Products Imported:</b> <b>{st['products_imported']}</b>\n"
            f"{get_emoji('redeem_icon')} <b>Keys Imported:</b> <b>{st['keys_imported']}</b>\n"
            f"{get_emoji('check_icon')} <b>Coupons Imported:</b> <b>{st['coupons_imported']}</b>"
        )
        await status_msg.edit_text(report, reply_markup=admin_kb(), parse_mode='HTML')
    except Exception as e:
        logger.error(f"Restore failed: {e}")
        await status_msg.edit_text(f"{get_emoji('shield_icon')} <b>Restore Failed!</b>\n<code>{html.escape(str(e))}</code>", reply_markup=admin_back_kb(), parse_mode='HTML')
    finally:
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception:
                pass


@dp.message(AdminStates.wait_for_restore_file)
async def admin_expect_restore_file(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer(f"{get_emoji('info_icon')} Please send a <code>.json</code> or <code>.db</code> document.", reply_markup=admin_back_kb(), parse_mode='HTML')


@dp.callback_query(F.data == "admin_toggle_bot")
async def toggle_bot(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    current = get_setting("bot_status", "ON")
    set_setting("bot_status", "OFF" if current == "ON" else "ON")
    await call.message.edit_reply_markup(reply_markup=admin_kb())


@dp.callback_query(F.data == "admin_view_stats")
async def admin_dashboard_stats(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    t_users = db_query("SELECT COUNT(*) FROM users", fetchone=True, commit=False)[0]
    t_resellers = db_query("SELECT COUNT(*) FROM users WHERE is_reseller=1", fetchone=True, commit=False)[0]
    t_prods = db_query("SELECT COUNT(*) FROM products", fetchone=True, commit=False)[0]
    t_keys = db_query("SELECT COUNT(*) FROM product_keys WHERE is_used=0", fetchone=True, commit=False)[0]
    t_rev = safe_float(db_query("SELECT SUM(spent) FROM users", fetchone=True, commit=False)[0], 0.0)
    msg = (
        f"{get_emoji('global_stats')} <b>BOT STATISTICS</b>\n━━━━━━━━━━━━━━━━━━\n"
        f"{get_emoji('profile')} Users: <b>{t_users}</b> | {get_emoji('reseller')} Resellers: <b>{t_resellers}</b>\n"
        f"{get_emoji('product_store')} Products: <b>{t_prods}</b> | {get_emoji('redeem_icon')} Keys: <b>{t_keys}</b>\n"
        f"{get_emoji('money_icon')} Revenue: <b>{fmt_curr(t_rev)}</b>"
    )
    await safe_edit_message(call, msg, admin_back_kb())


@dp.callback_query(F.data == "admin_user_control_start")
async def admin_user_control_start(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("Download Full User List", callback_data="admin_download_userlist")],
        [btn("Back to Admin", callback_data="admin_panel_back")]
    ])
    await safe_edit_message(call, f"{get_emoji('profile')} <b>User Control</b>\nEnter <b>User ID</b> or <b>@Username</b>:", kb)
    await state.set_state(AdminStates.manage_target_user)


@dp.callback_query(F.data == "admin_download_userlist")
async def admin_download_userlist(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    users = db_query("SELECT username, user_id, phone, balance, orders_count, is_reseller, language FROM users", fetchall=True, commit=False)
    if not users:
        return await call.answer("No users found.", show_alert=True)
    lines = ["FULL USER LIST", "=" * 80]
    for u in users:
        lines.append(f"UID: {u[1]} | UNAME: {u[0] or 'None'} | LANG: {u[6] or 'en'} | BAL: ₹{safe_float(u[3]):.2f} | BUY: {u[4]} | RES: {'YES' if u[5] else 'NO'}")
    doc = BufferedInputFile("\n".join(lines).encode("utf-8"), filename=f"users_{datetime.now().strftime('%Y%m%d')}.txt")
    await call.message.answer_document(document=doc, caption="User list exported.")
    await call.answer()


@dp.message(AdminStates.manage_target_user)
async def process_user_lookup(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    target = (m.text or "").strip().lstrip("@")
    user_q = db_query("SELECT user_id, first_name, username, balance, is_reseller, orders_count, spent, joined_date, is_banned, warnings FROM users WHERE user_id=? OR username=? COLLATE NOCASE", (target, target), fetchone=True, commit=False)
    if not user_q:
        return await m.answer("User not found.", reply_markup=admin_back_kb(), parse_mode='HTML')
    u_id, u_name, u_user, bal, is_res, orders, spent, joined, is_banned, warnings = user_q
    await state.update_data(target_u_id=u_id)
    text = (
        f"{get_emoji('profile')} <b>{html.escape(str(u_name))}</b> (@{html.escape(str(u_user or 'None'))})\n"
        f"{get_emoji('grid_id')} <code>{u_id}</code> | {'BANNED' if is_banned else 'ACTIVE'}\n"
        f"{get_emoji('wallet')} {fmt_curr(safe_float(bal))} | {get_emoji('total_orders')} {orders} | {get_emoji('total_spent')} {fmt_curr(safe_float(spent))}"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("Add Funds", callback_data=f"usrctrl_add_{u_id}"), btn("Minus Funds", callback_data=f"usrctrl_min_{u_id}")],
        [btn("Unban" if is_banned else "Ban", callback_data=f"usrctrl_ban_{u_id}"), btn("Warn", callback_data=f"usrctrl_warn_{u_id}")],
        [btn("Back to Admin", callback_data="admin_panel_back")]
    ])
    await m.answer(text, reply_markup=kb, parse_mode='HTML')


@dp.callback_query(F.data.startswith("usrctrl_"))
async def handle_user_actions(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    _, action, u_id_str = call.data.split("_", 2)
    u_id = int(u_id_str)
    await state.update_data(target_u_id=u_id)
    if action == "ban":
        cur = db_query("SELECT is_banned FROM users WHERE user_id=?", (u_id,), fetchone=True, commit=False)[0]
        if cur == 0:
            kb = InlineKeyboardMarkup(inline_keyboard=[[btn("Confirm Ban", callback_data=f"confirm_ban_{u_id}"), btn("Cancel", callback_data="admin_user_control_start")]])
            await safe_edit_message(call, f"Ban user <code>{u_id}</code>?", kb)
            await state.set_state(AdminStates.confirm_ban)
        else:
            db_query("UPDATE users SET is_banned=0 WHERE user_id=?", (u_id,))
            invalidate_user_cache(u_id)
            await call.answer("User unbanned!", show_alert=True)
    elif action == "add":
        await safe_edit_message(call, "Enter amount to <b>ADD</b>:", admin_back_kb())
        await state.set_state(AdminStates.wait_for_add_money)
    elif action == "min":
        await safe_edit_message(call, "Enter amount to <b>DEDUCT</b>:", admin_back_kb())
        await state.set_state(AdminStates.wait_for_minus_money)
    elif action == "warn":
        await safe_edit_message(call, "Type warning message:", admin_back_kb())
        await state.set_state(AdminStates.wait_for_warning)


@dp.callback_query(F.data.startswith("confirm_ban_"))
async def confirm_ban(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    u_id = int(call.data.split("_")[2])
    db_query("UPDATE users SET is_banned=1 WHERE user_id=?", (u_id,))
    invalidate_user_cache(u_id)
    await state.clear()
    await call.answer("User banned!", show_alert=True)
    await back_to_admin(call, state)


@dp.message(AdminStates.wait_for_add_money)
async def exec_add_money(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    try:
        amt = float((m.text or "").strip())
        u_id = (await state.get_data())['target_u_id']
        db_query("UPDATE users SET balance = balance + ? WHERE user_id=?", (amt, u_id))
        invalidate_user_cache(u_id)
        await m.answer(f"{get_emoji('check_icon')} Added {fmt_curr(amt)} to <code>{u_id}</code>.", reply_markup=admin_kb(), parse_mode='HTML')
        await state.clear()
    except ValueError:
        await m.answer("Enter a valid number.")


@dp.message(AdminStates.wait_for_minus_money)
async def exec_minus_money(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    try:
        amt = float((m.text or "").strip())
        u_id = (await state.get_data())['target_u_id']
        db_query("UPDATE users SET balance = MAX(balance - ?, 0) WHERE user_id=?", (amt, u_id))
        invalidate_user_cache(u_id)
        await m.answer(f"{get_emoji('check_icon')} Deducted {fmt_curr(amt)} from <code>{u_id}</code>.", reply_markup=admin_kb(), parse_mode='HTML')
        await state.clear()
    except ValueError:
        await m.answer("Enter a valid number.")


@dp.message(AdminStates.wait_for_warning)
async def exec_warn_user(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    u_id = (await state.get_data())['target_u_id']
    db_query("UPDATE users SET warnings = warnings + 1 WHERE user_id=?", (u_id,))
    try:
        await bot.send_message(u_id, f"{get_emoji('shield_icon')} <b>ADMIN WARNING:</b>\n\n{html.escape(m.text or '')}", parse_mode='HTML')
    except Exception:
        pass
    await m.answer(f"{get_emoji('check_icon')} Warning sent to <code>{u_id}</code>.", reply_markup=admin_kb(), parse_mode='HTML')
    await state.clear()


# --- Add Product ---
@dp.callback_query(F.data == "admin_add_prod")
async def add_prod_start(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    kb_rows = [[btn(cat, callback_data=make_cb("addprod_cat_", cat))] for cat in FIXED_CATEGORIES]
    kb_rows.append([btn("Cancel", callback_data="admin_panel_back")])
    await safe_edit_message(call, "<b>Step 1:</b> Choose <b>Category</b>:", InlineKeyboardMarkup(inline_keyboard=kb_rows))


@dp.callback_query(F.data.startswith("addprod_cat_"))
async def add_prod_category_selected(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await state.update_data(cat=resolve_cb(call.data, "addprod_cat_"))
    await safe_edit_message(call, "<b>Step 2:</b> Enter <b>PANEL NAME</b>:", admin_back_kb())
    await state.set_state(AdminStates.add_prod_panel_name)


@dp.message(AdminStates.add_prod_panel_name)
async def add_prod_panel_name(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    await state.update_data(panel_name=(m.text or "").strip())
    await m.answer("<b>Step 3:</b> Enter <b>PACKAGE NAME</b>:", parse_mode='HTML')
    await state.set_state(AdminStates.add_prod_name)


@dp.message(AdminStates.add_prod_name)
async def add_prod_name(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    await state.update_data(name=(m.text or "").strip())
    await m.answer("Enter <b>Validity</b> (e.g., <code>1 Day</code>, <code>24 Hours</code>, <code>30 Days</code>):", parse_mode='HTML')
    await state.set_state(AdminStates.add_prod_validity)


@dp.message(AdminStates.add_prod_validity)
async def add_prod_validity(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    await state.update_data(validity=(m.text or "").strip())
    await m.answer("Enter <b>Device Limit</b>:", parse_mode='HTML')
    await state.set_state(AdminStates.add_prod_device_limit)


@dp.message(AdminStates.add_prod_device_limit)
async def add_prod_device_limit(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    await state.update_data(device_limit=(m.text or "").strip())
    await m.answer("Enter <b>User Price (₹)</b>:", parse_mode='HTML')
    await state.set_state(AdminStates.add_prod_price)


@dp.message(AdminStates.add_prod_price)
async def add_prod_price(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    try:
        await state.update_data(price=float((m.text or "").strip()))
        await m.answer("Enter <b>Reseller Price (₹)</b>:", parse_mode='HTML')
        await state.set_state(AdminStates.add_prod_reseller_price)
    except ValueError:
        await m.answer("Enter a valid number.")


@dp.message(AdminStates.add_prod_reseller_price)
async def add_prod_reseller_price(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    try:
        await state.update_data(reseller_price=float((m.text or "").strip()))
        await m.answer("Enter <b>APK Download Link</b> (or type <code>none</code>):", parse_mode='HTML')
        await state.set_state(AdminStates.add_prod_apk)
    except ValueError:
        await m.answer("Enter a valid number.")


@dp.message(AdminStates.add_prod_apk)
async def add_prod_apk(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    val = (m.text or "").strip()
    await state.update_data(apk="" if val.lower() == "none" else val)
    await m.answer("Enter <b>Reseller Product PID</b> (or type <code>none</code>):", parse_mode='HTML')
    await state.set_state(AdminStates.add_prod_pid)


@dp.message(AdminStates.add_prod_pid)
async def add_prod_pid(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    val = (m.text or "").strip()
    pid = "" if val.lower() == "none" else val
    await state.update_data(product_pid=pid)
    await m.answer("Enter <b>Duration String</b> (e.g., <code>24 Hours</code>, <code>7 Days</code>, or <code>none</code>):", parse_mode='HTML')
    await state.set_state(AdminStates.add_prod_duration)


@dp.message(AdminStates.add_prod_duration)
async def add_prod_duration(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    val = (m.text or "").strip()
    dur = "" if val.lower() == "none" else val
    await state.update_data(duration_string=dur)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("V2 / Direct Key", callback_data="keytype_V2"), btn("V1 / Device-Lock", callback_data="keytype_V1")]
    ])
    await m.answer("Select <b>Key Type</b>:", reply_markup=kb, parse_mode='HTML')


@dp.callback_query(F.data.startswith("keytype_"))
async def add_prod_key_type(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await state.update_data(key_type=call.data.split("_", 1)[1])
    kb = InlineKeyboardMarkup(inline_keyboard=[[btn("Skip Local Keys (API-only)", callback_data="skip_local_keys")]])
    await safe_edit_message(call, "Paste <b>Keys</b> (1 per line) or tap Skip:", kb)
    await state.set_state(AdminStates.add_prod_keys)
    await call.answer()


def _persist_new_product(data: Dict[str, Any], keys: List[str]) -> int:
    panel_folder, dur_label = _canonical_panel_folder(
        data.get('panel_name', ''),
        data.get('name', ''),
        data.get('duration_string') or data.get('validity') or ''
    )
    conn = _connect_db()
    try:
        c = conn.cursor()
        c.execute(
            "INSERT INTO products (category, panel_name, name, price_inr, reseller_price, stock, apk_link, validity, device_limit, product_pid, duration_string, key_type, is_active) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)",
            (
                data['cat'], panel_folder, data['name'], data['price'], data['reseller_price'],
                len(keys), data['apk'], data['validity'], data['device_limit'],
                data.get('product_pid', ''), data.get('duration_string') or dur_label, data.get('key_type', 'V2')
            )
        )
        prod_id = c.lastrowid
        for k in keys:
            c.execute("INSERT INTO product_keys (product_id, key_text, is_used) VALUES (?, ?, 0)", (prod_id, k))
        conn.commit()
        return prod_id
    finally:
        conn.close()


@dp.message(AdminStates.add_prod_keys)
async def add_prod_keys(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    raw = (m.text or "").strip()
    keys = [] if raw.lower() in {"none", "skip", "no", "0", "-"} else [k.strip() for k in raw.splitlines() if k.strip()]
    data = await state.get_data()
    _persist_new_product(data, keys)
    await m.answer(f"{get_emoji('check_icon')} <b>Product Added!</b>\n{html.escape(data['panel_name'])} -> {html.escape(data['name'])}\nStock: {len(keys)}", reply_markup=admin_kb(), parse_mode='HTML')
    await state.clear()


@dp.callback_query(F.data == "skip_local_keys", AdminStates.add_prod_keys)
async def skip_local_keys(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    data = await state.get_data()
    _persist_new_product(data, [])
    await safe_edit_message(call, f"{get_emoji('check_icon')} <b>API Product Added!</b>\n{html.escape(data['panel_name'])} -> {html.escape(data['name'])}", admin_kb())
    await state.clear()
    await call.answer()


# --- Manage Products (Paginated) ---
@dp.callback_query(F.data == "admin_manage_prods")
@dp.callback_query(F.data.startswith("admin_manage_prods_page_"))
async def admin_manage_prods(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    page = 0
    if call.data.startswith("admin_manage_prods_page_"):
        try:
            page = max(0, int(call.data.rsplit("_", 1)[1]))
        except ValueError:
            page = 0
    per_page = 8
    prods = db_query("SELECT id, name, category, panel_name, stock, is_active FROM products ORDER BY id DESC", fetchall=True, commit=False) or []
    if not prods:
        return await safe_edit_message(call, "No products in database.", admin_back_kb())
    total_pages = (len(prods) - 1) // per_page + 1
    page = min(page, total_pages - 1)
    page_prods = prods[page * per_page:(page + 1) * per_page]
    kb_rows = []
    for p in page_prods:
        panel_name = p[3] or "General"
        kb_rows.append([btn(f"{panel_name} - {p[1]} (Stock: {p[4] or 0})", callback_data=f"admin_view_p_{p[0]}")])
    nav_row = []
    if page > 0:
        nav_row.append(btn("Prev", callback_data=f"admin_manage_prods_page_{page - 1}"))
    if (page + 1) * per_page < len(prods):
        nav_row.append(btn("Next", callback_data=f"admin_manage_prods_page_{page + 1}"))
    if nav_row:
        kb_rows.append(nav_row)
    kb_rows.append([btn("Back to Admin", callback_data="admin_panel_back")])
    await safe_edit_message(call, f"{get_emoji('product_store')} <b>Manage Products:</b> Page {page + 1}/{total_pages}", InlineKeyboardMarkup(inline_keyboard=kb_rows))


@dp.callback_query(F.data.startswith("admin_view_p_"))
async def admin_view_product_cb(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    p_id = int(call.data.split("_")[3])
    await render_product_detail(call, p_id)


async def render_product_detail(call: CallbackQuery, p_id: int):
    sync_product_stock(p_id)
    prod = db_query("SELECT * FROM products WHERE id=?", (p_id,), fetchone=True, commit=False)
    if not prod:
        return await call.answer("Product not found!", show_alert=True)
    panel_name = prod[2] or "General"
    price_inr = safe_float(prod[4])
    reseller_price = safe_float(prod[5])
    api_pid = prod[11] if len(prod) > 11 and prod[11] else "None"
    duration_str = prod[12] if len(prod) > 12 and prod[12] else "None"
    key_type = prod[13] if len(prod) > 13 and prod[13] else "V2"
    text = (
        f"{get_emoji('product_store')} <b>PRODUCT DETAILS</b>\n━━━━━━━━━━━━━━━━━━\n"
        f"<b>ID:</b> <code>{prod[0]}</code>\n"
        f"<b>Panel Name:</b> {html.escape(str(panel_name))}\n"
        f"<b>Package:</b> {html.escape(str(prod[3]))}\n"
        f"<b>User Price:</b> {fmt_curr(price_inr)}\n"
        f"<b>Reseller Price:</b> {fmt_curr(reseller_price)}\n"
        f"<b>Stock:</b> {prod[6] or 0}\n"
        f"<b>Validity:</b> {html.escape(str(prod[8]))} | <b>Duration:</b> {html.escape(str(duration_str))}\n"
        f"<b>Limit:</b> {html.escape(str(prod[9]))} | <b>API PID:</b> <code>{html.escape(str(api_pid))}</code> | <b>Type:</b> <code>{html.escape(str(key_type))}</code>\n"
        f"<b>Status:</b> {'Active' if prod[10] else 'Hidden'}"
    )
    toggle_text = "Hide Product" if prod[10] else "Unhide Product"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("Edit Panel Name", callback_data=f"edit_p_{p_id}_panel_name"), btn("Edit Package", callback_data=f"edit_p_{p_id}_name")],
        [btn("Edit Price", callback_data=f"edit_p_{p_id}_price"), btn("Edit R-Price", callback_data=f"edit_p_{p_id}_rprice")],
        [btn("Edit Validity", callback_data=f"edit_p_{p_id}_validity"), btn("Edit Duration", callback_data=f"edit_p_{p_id}_duration")],
        [btn("Edit Device", callback_data=f"edit_p_{p_id}_device"), btn("Edit APK", callback_data=f"edit_p_{p_id}_apk")],
        [btn("Edit API PID", callback_data=f"edit_p_{p_id}_pid"), btn("Edit Key Type", callback_data=f"edit_p_{p_id}_key_type")],
        [btn("Add Keys", callback_data=f"edit_p_{p_id}_keys"), btn("Delete Key", callback_data=f"delkey_p_{p_id}")],
        [btn(toggle_text, callback_data=f"toggle_p_{p_id}"), btn("Delete Product", callback_data=f"delete_p_{p_id}")],
        [btn("BACK", callback_data="admin_manage_prods")]
    ])
    await safe_edit_message(call, text, kb)


@dp.callback_query(F.data.startswith("toggle_p_"))
async def admin_toggle_product(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    p_id = int(call.data.split("_")[2])
    cur = db_query("SELECT is_active FROM products WHERE id=?", (p_id,), fetchone=True, commit=False)
    if not cur:
        return await call.answer("Product not found!", show_alert=True)
    new_val = 0 if cur[0] == 1 else 1
    db_query("UPDATE products SET is_active=? WHERE id=?", (new_val, p_id))
    await call.answer("Visibility updated!", show_alert=True)
    await render_product_detail(call, p_id)


@dp.callback_query(F.data.startswith("edit_p_"))
async def start_edit_product(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    parts = call.data.split("_", 3)
    if len(parts) < 4:
        return await call.answer("Invalid callback.", show_alert=True)
    await call.answer()
    p_id = int(parts[2])
    field = parts[3]
    await state.update_data(edit_p_id=p_id, edit_field=field)
    if field == "keys":
        await safe_edit_message(call, "Paste <b>NEW KEYS</b> (1 per line):", admin_back_kb())
        await state.set_state(AdminStates.wait_for_add_keys)
    else:
        labels = {
            'cat': 'New Category',
            'panel_name': 'New Panel Name',
            'name': 'New Package Name',
            'price': 'New User Price (₹)',
            'rprice': 'New Reseller Price (₹)',
            'validity': 'New Validity',
            'duration': 'New Duration String (e.g. 24 Hours)',
            'device': 'New Device Limit',
            'apk': 'New APK Link (or none)',
            'pid': 'New Panel API Product ID (or none)',
            'key_type': 'New Key Type (V2 or V1)'
        }
        await safe_edit_message(call, f"Enter <b>{labels.get(field, field)}</b>:", admin_back_kb())
        await state.set_state(AdminStates.wait_for_new_value)


@dp.message(AdminStates.wait_for_new_value)
async def process_edit_value(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    data = await state.get_data()
    p_id = data['edit_p_id']
    field = data['edit_field']
    new_val: Any = (m.text or "").strip()

    if field in ['price', 'rprice']:
        try:
            new_val = float(new_val)
        except ValueError:
            return await m.answer("Enter a valid number.")
    elif field in ('apk', 'pid', 'duration'):
        new_val = "" if new_val.lower() == "none" else new_val
    elif field == 'key_type':
        new_val = new_val.upper()
        if new_val not in ("V1", "V2"):
            return await m.answer("Enter <code>V1</code> or <code>V2</code>.", parse_mode='HTML')

    col_map = {
        'cat': 'category',
        'panel_name': 'panel_name',
        'name': 'name',
        'price': 'price_inr',
        'rprice': 'reseller_price',
        'validity': 'validity',
        'duration': 'duration_string',
        'device': 'device_limit',
        'apk': 'apk_link',
        'pid': 'product_pid',
        'key_type': 'key_type',
    }
    if field not in col_map:
        await state.clear()
        return await m.answer("Invalid field.", reply_markup=admin_kb(), parse_mode='HTML')
    db_query(f"UPDATE products SET {col_map[field]}=? WHERE id=?", (new_val, p_id))
    await m.answer(f"{get_emoji('check_icon')} <b>Product updated!</b>", reply_markup=admin_kb(), parse_mode='HTML')
    await state.clear()


@dp.message(AdminStates.wait_for_add_keys)
async def process_add_keys(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    data = await state.get_data()
    p_id = data.get('edit_p_id')
    if not p_id:
        await state.clear()
        return await m.answer("Session expired.", reply_markup=admin_kb(), parse_mode='HTML')
    raw = (m.text or "").strip()
    keys = [line.strip() for chunk in raw.splitlines() for line in chunk.split(",") if line.strip()]
    if not keys:
        return await m.answer("No valid keys found.", reply_markup=admin_back_kb(), parse_mode='HTML')
    conn = _connect_db()
    try:
        c = conn.cursor()
        for k in keys:
            c.execute("INSERT INTO product_keys (product_id, key_text, is_used) VALUES (?, ?, 0)", (p_id, k))
        unused = c.execute("SELECT COUNT(*) FROM product_keys WHERE product_id=? AND is_used=0", (p_id,)).fetchone()[0]
        c.execute("UPDATE products SET stock=? WHERE id=?", (unused, p_id))
        conn.commit()
    finally:
        conn.close()
    await m.answer(f"{get_emoji('check_icon')} <b>{len(keys)} keys added!</b> Stock: <b>{unused}</b>", reply_markup=admin_kb(), parse_mode='HTML')
    await state.clear()


@dp.callback_query(F.data.startswith("delete_p_"))
async def admin_delete_product(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    p_id = int(call.data.split("_")[2])
    db_query("DELETE FROM products WHERE id=?", (p_id,))
    db_query("DELETE FROM product_keys WHERE product_id=?", (p_id,))
    await call.answer("Product deleted!", show_alert=True)
    await admin_manage_prods(call)


@dp.callback_query(F.data.startswith("delkey_p_"))
async def admin_delete_key_start(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    p_id = int(call.data.split("_")[2])
    await state.update_data(del_p_id=p_id)
    await safe_edit_message(call, "Send exact <b>key text</b> to delete:", admin_back_kb())
    await state.set_state(AdminStates.wait_for_delete_key)


@dp.message(AdminStates.wait_for_delete_key)
async def process_delete_key(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    p_id = (await state.get_data())['del_p_id']
    key_to_delete = (m.text or "").strip()
    key_data = db_query("SELECT id, is_used FROM product_keys WHERE product_id=? AND key_text=?", (p_id, key_to_delete), fetchone=True, commit=False)
    if not key_data:
        return await m.answer("Key not found.", reply_markup=admin_back_kb(), parse_mode='HTML')
    if key_data[1] == 1:
        return await m.answer("Cannot delete already used key.", reply_markup=admin_back_kb(), parse_mode='HTML')
    db_query("DELETE FROM product_keys WHERE id=?", (key_data[0],))
    sync_product_stock(p_id)
    await m.answer(f"{get_emoji('check_icon')} Key deleted!", reply_markup=admin_kb(), parse_mode='HTML')
    await state.clear()


@dp.callback_query(F.data == "admin_bulk_keys")
@dp.callback_query(F.data.startswith("admin_bulk_keys_page_"))
async def admin_bulk_keys(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    page = 0
    if call.data.startswith("admin_bulk_keys_page_"):
        try:
            page = max(0, int(call.data.rsplit("_", 1)[1]))
        except ValueError:
            page = 0
    per_page = 8
    prods = db_query("SELECT id, name, category, panel_name, stock FROM products ORDER BY id DESC", fetchall=True, commit=False) or []
    if not prods:
        return await safe_edit_message(call, "No products found.", admin_back_kb())
    total_pages = (len(prods) - 1) // per_page + 1
    page = min(page, total_pages - 1)
    page_prods = prods[page * per_page:(page + 1) * per_page]
    kb_rows = []
    for p in page_prods:
        panel_name = p[3] or "General"
        kb_rows.append([btn(f"{panel_name} - {p[1]} (Stock: {p[4] or 0})", callback_data=f"bulkkeys_p_{p[0]}")])
    nav_row = []
    if page > 0:
        nav_row.append(btn("Prev", callback_data=f"admin_bulk_keys_page_{page - 1}"))
    if (page + 1) * per_page < len(prods):
        nav_row.append(btn("Next", callback_data=f"admin_bulk_keys_page_{page + 1}"))
    if nav_row:
        kb_rows.append(nav_row)
    kb_rows.append([btn("Back to Admin", callback_data="admin_panel_back")])
    await safe_edit_message(call, f"{get_emoji('redeem_icon')} <b>Bulk Add Keys:</b> Page {page + 1}/{total_pages}", InlineKeyboardMarkup(inline_keyboard=kb_rows))


@dp.callback_query(F.data.startswith("bulkkeys_p_"))
async def admin_bulk_keys_select(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    p_id = int(call.data.split("_")[2])
    prod = db_query("SELECT name, category, panel_name FROM products WHERE id=?", (p_id,), fetchone=True, commit=False)
    if not prod:
        return await call.answer("Product not found.", show_alert=True)
    await state.update_data(edit_p_id=p_id)
    await state.set_state(AdminStates.wait_for_add_keys)
    await safe_edit_message(call, f"{get_emoji('redeem_icon')} <b>Bulk Add Keys -> {html.escape(str(prod[2]))} / {html.escape(str(prod[0]))}</b>\n\nSend keys now (1 key per line):", admin_back_kb())
    await call.answer()


@dp.callback_query(F.data == "admin_reseller_api")
async def admin_reseller_api(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    cfg = get_reseller_config()
    status = cfg["status"].upper()
    raw_key = cfg["api_key"]
    masked_key = f"{raw_key[:10]}...{raw_key[-4:]}" if len(raw_key) > 12 else (raw_key or "Not Set")
    text = (
        f"{get_emoji('info_icon')} <b>PANEL API v1 SETTINGS</b>\n━━━━━━━━━━━━━━━━━━\n"
        f"Base URL: <code>{html.escape(cfg['url'])}</code>\n"
        f"API Key: <code>{html.escape(masked_key)}</code>\n"
        f"Auth: <code>Bearer Token</code>\n"
        f"Auto-Sync: <b>Enabled on API Add</b>\n"
        f"Status: <b>{'ON' if status == 'ON' else 'OFF'}</b>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("Edit Base URL", callback_data="reseller_edit_url"), btn("Edit API Key", callback_data="reseller_edit_api_key")],
        [btn("Auto-Sync Catalog", callback_data="reseller_sync_catalog"), btn("Check API Balance", callback_data="reseller_check_balance")],
        [btn("View API Catalog", callback_data="reseller_view_catalog"), btn(f"Toggle API: {status}", callback_data="reseller_toggle_api")],
        [btn("Back to Admin", callback_data="admin_panel_back")]
    ])
    await safe_edit_message(call, text, kb)


@dp.callback_query(F.data == "reseller_sync_catalog")
async def reseller_sync_catalog_cb(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer("Syncing catalog from API...", show_alert=False)
    res = await sync_catalog_from_api(update_existing=True)
    if not res.get("ok"):
        return await safe_edit_message(
            call,
            f"{get_emoji('shield_icon')} <b>Catalog Sync Failed</b>\n<code>{html.escape(str(res.get('error')))}</code>",
            admin_back_kb()
        )
    msg = (
        f"{get_emoji('check_icon')} <b>CATALOG AUTO-SYNC COMPLETE!</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"<b>API Items Found:</b> {res['total_api_items']}\n"
        f"<b>New Added:</b> {res['added']}\n"
        f"<b>Updated:</b> {res['updated']}\n\n"
        f"All panels are now grouped by Panel Name with durations & prices inside."
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("Panel API Settings", callback_data="admin_reseller_api")],
        [btn("Back to Admin", callback_data="admin_panel_back")]
    ])
    await safe_edit_message(call, msg, kb)


@dp.callback_query(F.data == "reseller_toggle_api")
async def reseller_toggle_api(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    cur = get_setting("reseller_api_status", "ON")
    set_setting("reseller_api_status", "OFF" if cur == "ON" else "ON")
    await call.answer("Toggled!", show_alert=False)
    await admin_reseller_api(call)


@dp.callback_query(F.data == "reseller_edit_url")
async def reseller_edit_url_start(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await safe_edit_message(call, "Send Panel API Base URL (e.g., <code>https://anixmodspanel.lol</code>):", admin_back_kb())
    await state.set_state(AdminStates.wait_for_reseller_url)


@dp.callback_query(F.data == "reseller_edit_api_key")
async def reseller_edit_api_key_start(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await safe_edit_message(call, "Send your new <b>Panel API Key</b> (Bearer token):\n<i>Catalog will auto-sync automatically after saving!</i>", admin_back_kb())
    await state.set_state(AdminStates.wait_for_reseller_api_key)


@dp.callback_query(F.data == "reseller_check_balance")
async def reseller_check_balance_cb(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer("Checking Panel API balance...")
    res = await fetch_panel_balance()
    if not res["ok"]:
        return await safe_edit_message(call, f"{get_emoji('shield_icon')} <b>Balance Check Failed</b>\n<code>{html.escape(str(res['error']))}</code>", admin_back_kb())
    pretty = html.escape(json.dumps(res["data"], indent=2)[:3500])
    await safe_edit_message(call, f"{get_emoji('wallet')} <b>PANEL API BALANCE</b>\n<pre>{pretty}</pre>", admin_back_kb())


@dp.callback_query(F.data == "reseller_view_catalog")
async def reseller_view_catalog_cb(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer("Fetching Panel API catalog...")
    res = await fetch_panel_catalog()
    if not res["ok"]:
        return await safe_edit_message(call, f"{get_emoji('shield_icon')} <b>Catalog Fetch Failed</b>\n<code>{html.escape(str(res['error']))}</code>", admin_back_kb())
    pretty = html.escape(json.dumps(res["data"], indent=2)[:3500])
    await safe_edit_message(call, f"{get_emoji('product_store')} <b>PANEL API CATALOG</b>\n<pre>{pretty}</pre>", admin_back_kb())


@dp.message(AdminStates.wait_for_reseller_url)
async def reseller_save_url(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    cleaned = _normalize_panel_base_url(m.text)
    if not cleaned.startswith("http"):
        return await m.answer("URL must start with https:// or http://", reply_markup=admin_back_kb(), parse_mode='HTML')
    set_setting("reseller_api_url", cleaned)
    await state.clear()
    await m.answer(f"{get_emoji('check_icon')} Panel API Base URL saved: <code>{html.escape(cleaned)}</code>", reply_markup=admin_kb(), parse_mode='HTML')


@dp.message(AdminStates.wait_for_reseller_api_key)
async def reseller_save_api_key(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    api_key = (m.text or "").strip()
    set_setting("reseller_api_key", api_key)
    await state.clear()
    status_msg = await m.answer(f"{get_emoji('check_icon')} Panel API Key saved!\n{get_emoji('info_icon')} Auto-syncing all panels from API...", parse_mode='HTML')
    sync_res = await sync_catalog_from_api(update_existing=True)
    if sync_res.get("ok"):
        await status_msg.edit_text(
            f"{get_emoji('check_icon')} <b>API Key Saved & Auto-Synced!</b>\n\n"
            f"<b>API Items:</b> {sync_res['total_api_items']}\n"
            f"<b>Added:</b> {sync_res['added']} | <b>Updated:</b> {sync_res['updated']}",
            reply_markup=admin_kb(),
            parse_mode='HTML'
        )
    else:
        await status_msg.edit_text(
            f"{get_emoji('check_icon')} <b>API Key Saved</b> (Auto-sync error: <code>{html.escape(str(sync_res.get('error')))}</code>)",
            reply_markup=admin_kb(),
            parse_mode='HTML'
        )


@dp.callback_query(F.data == "admin_reseller_menu")
async def admin_reseller_menu(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    status = get_setting("reseller_system_status", "ON")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn(f"System: {status}", callback_data="admin_toggle_reseller_sys")],
        [btn("Add / Remove Reseller", callback_data="admin_reseller_manage")],
        [btn("Back to Admin", callback_data="admin_panel_back")]
    ])
    await safe_edit_message(call, f"{get_emoji('reseller')} <b>RESELLER MGMT</b>", kb)


@dp.callback_query(F.data == "admin_toggle_reseller_sys")
async def admin_toggle_reseller_sys(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    cur = get_setting("reseller_system_status", "ON")
    set_setting("reseller_system_status", "OFF" if cur == "ON" else "ON")
    await admin_reseller_menu(call)


@dp.callback_query(F.data == "admin_reseller_manage")
async def admin_reseller_manage(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await safe_edit_message(call, "Send User ID to toggle Reseller status:", admin_back_kb())
    await state.set_state(AdminStates.reseller_manage_id)


@dp.message(AdminStates.reseller_manage_id)
async def reseller_manage_exec(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    try:
        uid = int((m.text or "").strip())
        u = db_query("SELECT is_reseller FROM users WHERE user_id=?", (uid,), fetchone=True, commit=False)
        if not u:
            return await m.answer("User not found.", reply_markup=admin_back_kb(), parse_mode='HTML')
        new_val = 0 if u[0] == 1 else 1
        db_query("UPDATE users SET is_reseller=?, reseller_since=?, account_type=? WHERE user_id=?", (new_val, datetime.now().strftime("%Y-%m-%d") if new_val else None, "Reseller" if new_val else "Regular", uid))
        invalidate_user_cache(uid)
        await m.answer(f"Reseller set to {'ON' if new_val else 'OFF'} for <code>{uid}</code>.", reply_markup=admin_kb(), parse_mode='HTML')
        await state.clear()
    except ValueError:
        await m.answer("Enter numeric User ID.")


@dp.callback_query(F.data == "admin_create_coupon")
async def admin_create_coupon(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await safe_edit_message(call, "Enter new coupon code:", admin_back_kb())
    await state.set_state(AdminStates.add_coupon_code)


@dp.message(AdminStates.add_coupon_code)
async def coupon_code_step(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    await state.update_data(code=(m.text or "").strip().upper())
    await m.answer("Enter coupon amount (₹):", parse_mode='HTML')
    await state.set_state(AdminStates.add_coupon_amount)


@dp.message(AdminStates.add_coupon_amount)
async def coupon_amount_step(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    try:
        await state.update_data(amount=float((m.text or "").strip()))
        await m.answer("Enter max uses:", parse_mode='HTML')
        await state.set_state(AdminStates.add_coupon_uses)
    except ValueError:
        await m.answer("Enter valid number.")


@dp.message(AdminStates.add_coupon_uses)
async def coupon_uses_step(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    try:
        uses = int((m.text or "").strip())
        d = await state.get_data()
        db_query("INSERT OR REPLACE INTO coupons (code, amount, uses_left) VALUES (?, ?, ?)", (d['code'], d['amount'], uses))
        await m.answer(f"Coupon <code>{html.escape(d['code'])}</code> created!", reply_markup=admin_kb(), parse_mode='HTML')
        await state.clear()
    except ValueError:
        await m.answer("Enter valid integer.")


@dp.callback_query(F.data == "admin_broadcast_btn")
async def admin_broadcast_start(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await safe_edit_message(call, "Send broadcast message (text or photo):", admin_back_kb())
    await state.set_state(AdminStates.broadcast_msg)


async def _send_broadcast_item(uid: int, text: Optional[str], photo_id: Optional[str], caption: Optional[str]) -> bool:
    try:
        if photo_id:
            await bot.send_photo(uid, photo_id, caption=caption, parse_mode='HTML')
        else:
            await bot.send_message(uid, text, parse_mode='HTML')
        return True
    except Exception:
        return False


@dp.message(AdminStates.broadcast_msg)
async def process_broadcast(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    users = db_query("SELECT user_id FROM users", fetchall=True, commit=False) or []
    photo_id = m.photo[-1].file_id if m.photo else None
    text = m.text if m.text else None
    caption = m.caption if m.caption else None
    sent = 0
    for i in range(0, len(users), 25):
        batch = users[i:i + 25]
        results = await asyncio.gather(*(_send_broadcast_item(u[0], text, photo_id, caption) for u in batch))
        sent += sum(1 for r in results if r)
        await asyncio.sleep(0.35)
    await m.answer(f"Broadcast sent to <b>{sent}</b> users.", reply_markup=admin_kb(), parse_mode='HTML')
    await state.clear()


@dp.callback_query(F.data == "admin_view_tickets")
async def admin_view_tickets(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    tickets = db_query("SELECT id, user_id, message, status FROM tickets WHERE status='Open' ORDER BY id DESC LIMIT 10", fetchall=True, commit=False) or []
    if not tickets:
        return await safe_edit_message(call, "No open tickets.", admin_back_kb())
    kb_rows = [[btn(f"#{t[0]} (User {t[1]}): {t[2][:25]}", callback_data=f"reply_t_{t[0]}")] for t in tickets]
    kb_rows.append([btn("Back to Admin", callback_data="admin_panel_back")])
    await safe_edit_message(call, "<b>Open Tickets:</b>", InlineKeyboardMarkup(inline_keyboard=kb_rows))


@dp.callback_query(F.data.startswith("reply_t_"))
async def reply_ticket_start(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    tid = int(call.data.split("_")[2])
    await state.update_data(reply_tid=tid)
    await safe_edit_message(call, f"Send reply for Ticket #{tid}:", admin_back_kb())
    await state.set_state(AdminStates.ticket_reply_msg)


@dp.message(AdminStates.ticket_reply_msg)
async def reply_ticket_send(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    tid = (await state.get_data())['reply_tid']
    t = db_query("SELECT user_id FROM tickets WHERE id=?", (tid,), fetchone=True, commit=False)
    if t:
        try:
            await bot.send_message(t[0], f"{get_emoji('support')} <b>Support Reply (#{tid}):</b>\n\n{html.escape(m.text or '')}", parse_mode='HTML')
        except Exception:
            pass
        db_query("UPDATE tickets SET status='Answered' WHERE id=?", (tid,))
    await m.answer(f"Reply sent for Ticket #{tid}.", reply_markup=admin_kb(), parse_mode='HTML')
    await state.clear()


@dp.callback_query(F.data == "admin_set_video")
async def admin_set_video(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await safe_edit_message(call, "Send Tutorial Video URL (or <code>None</code>):", admin_back_kb())
    await state.set_state(AdminStates.wait_for_howto_video)


@dp.message(AdminStates.wait_for_howto_video)
async def save_video_link(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    set_setting("how_to_video", (m.text or "").strip())
    await m.answer("Tutorial video updated!", reply_markup=admin_kb(), parse_mode='HTML')
    await state.clear()


@dp.callback_query(F.data == "admin_edit_emojis")
async def admin_edit_emojis_menu(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    slots = list(DEFAULT_EMOJIS.keys())
    kb_rows = []
    for i in range(0, len(slots), 2):
        row = [btn(slots[i], callback_data=f"edit_emoji_{slots[i]}")]
        if i + 1 < len(slots):
            row.append(btn(slots[i + 1], callback_data=f"edit_emoji_{slots[i + 1]}"))
        kb_rows.append(row)
    kb_rows.append([btn("Back to Admin", callback_data="admin_panel_back")])
    await safe_edit_message(call, "<b>Select Emoji Slot:</b>", InlineKeyboardMarkup(inline_keyboard=kb_rows))


@dp.callback_query(F.data.startswith("edit_emoji_"))
async def admin_edit_emoji_slot(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    slot = call.data.split("edit_emoji_", 1)[1]
    await state.update_data(emoji_slot=slot)
    await safe_edit_message(call, f"Send numeric Custom Emoji ID for <code>{slot}</code>:", admin_back_kb())
    await state.set_state(AdminStates.wait_for_emoji_slot)


@dp.message(AdminStates.wait_for_emoji_slot)
async def admin_save_emoji_slot(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    slot = (await state.get_data())['emoji_slot']
    eid = (m.text or "").strip()
    if not eid.isdigit():
        return await m.answer("Enter numeric emoji ID.")
    set_setting(f"emoji_{slot}", eid)
    await m.answer(f"Emoji <code>{slot}</code> updated to <code>{eid}</code>!", reply_markup=admin_kb(), parse_mode='HTML')
    await state.clear()


@dp.callback_query(F.data == "admin_setup_sgvip")
async def admin_setup_sgvip(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await safe_edit_message(call, "Send <b>SGVIP API Token</b>:", admin_back_kb())
    await state.set_state(AdminStates.wait_for_sgvip_token)


@dp.message(AdminStates.wait_for_sgvip_token)
async def save_sgvip_token(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    set_setting("sgvip_token", (m.text or "").strip())
    await m.answer("SGVIP Token saved!", reply_markup=admin_kb(), parse_mode='HTML')
    await state.clear()


@dp.callback_query(F.data == "admin_edit_ui_menu")
async def admin_edit_ui_menu(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("Start Menu Text", callback_data="edit_ui_start_menu")],
        [btn("Add Balance Text", callback_data="edit_ui_add_balance_menu")],
        [btn("Back to Admin", callback_data="admin_panel_back")]
    ])
    await safe_edit_message(call, "<b>Edit UI Texts:</b>", kb)


@dp.callback_query(F.data.startswith("edit_ui_"))
async def edit_ui_start(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    key = call.data.split("edit_ui_", 1)[1]
    await state.update_data(ui_key=key)
    await safe_edit_message(call, f"Send new HTML template for <code>{key}</code>:", admin_back_kb())
    await state.set_state(AdminStates.edit_ui_text)


@dp.message(AdminStates.edit_ui_text)
async def save_ui_text(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    key = (await state.get_data())['ui_key']
    set_setting(f"ui_{key}", m.text or "")
    await m.answer(f"UI text <code>{key}</code> updated!", reply_markup=admin_kb(), parse_mode='HTML')
    await state.clear()


@dp.callback_query(F.data == "admin_edit_reseller_price")
async def admin_edit_reseller_price(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await safe_edit_message(call, "Send <code>product_id new_reseller_price</code>:", admin_back_kb())
    await state.set_state(AdminStates.edit_reseller_price)


@dp.message(AdminStates.edit_reseller_price)
async def save_reseller_price(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    try:
        pid_s, price_s = (m.text or "").strip().split()
        db_query("UPDATE products SET reseller_price=? WHERE id=?", (float(price_s), int(pid_s)))
        await m.answer("Reseller price updated!", reply_markup=admin_kb(), parse_mode='HTML')
        await state.clear()
    except Exception:
        await m.answer("Format: <code>product_id price</code>", parse_mode='HTML')


@dp.callback_query(F.data == "admin_set_reseller_fee")
async def admin_set_reseller_fee(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await safe_edit_message(call, "Enter new Reseller Setup Fee (₹):", admin_back_kb())
    await state.set_state(AdminStates.wait_for_reseller_setup_fee)


@dp.message(AdminStates.wait_for_reseller_setup_fee)
async def save_reseller_fee(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    try:
        set_setting("reseller_setup_fee", str(float((m.text or "").strip())))
        await m.answer("Reseller fee updated!", reply_markup=admin_kb(), parse_mode='HTML')
        await state.clear()
    except ValueError:
        await m.answer("Enter a valid number.")


@dp.callback_query(F.data == "admin_set_reseller_min")
async def admin_set_reseller_min(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await safe_edit_message(call, "Enter new Reseller Minimum Balance (₹):", admin_back_kb())
    await state.set_state(AdminStates.wait_for_reseller_min_balance)


@dp.message(AdminStates.wait_for_reseller_min_balance)
async def save_reseller_min(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    try:
        set_setting("reseller_min_balance", str(float((m.text or "").strip())))
        await m.answer("Minimum balance updated!", reply_markup=admin_kb(), parse_mode='HTML')
        await state.clear()
    except ValueError:
        await m.answer("Enter a valid number.")


@dp.callback_query(F.data == "admin_set_support_links")
async def admin_set_support_links(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await safe_edit_message(call, "Send Telegram Support URL:", admin_back_kb())
    await state.set_state(AdminStates.wait_for_support_telegram)


@dp.message(AdminStates.wait_for_support_telegram)
async def save_support_tg(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    set_setting("support_telegram", (m.text or "").strip())
    await m.answer("Now send WhatsApp Support URL:", parse_mode='HTML')
    await state.set_state(AdminStates.wait_for_support_whatsapp)


@dp.message(AdminStates.wait_for_support_whatsapp)
async def save_support_wa(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    set_setting("support_whatsapp", (m.text or "").strip())
    await m.answer("Support links updated!", reply_markup=admin_kb(), parse_mode='HTML')
    await state.clear()


@dp.callback_query(F.data == "admin_set_category_emojis")
async def admin_set_category_emojis(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    kb_rows = [[btn(cat, callback_data=make_cb("cat_emoji_", cat))] for cat in FIXED_CATEGORIES]
    kb_rows.append([btn("Back to Admin", callback_data="admin_panel_back")])
    await safe_edit_message(call, "Choose category to set emoji ID:", InlineKeyboardMarkup(inline_keyboard=kb_rows))


@dp.callback_query(F.data.startswith("cat_emoji_"))
async def select_cat_emoji(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    cat = resolve_cb(call.data, "cat_emoji_")
    await state.update_data(emoji_cat=cat)
    await safe_edit_message(call, f"Send numeric Emoji ID for <b>{html.escape(cat)}</b>:", admin_back_kb())
    await state.set_state(AdminStates.wait_for_category_emoji)


@dp.message(AdminStates.wait_for_category_emoji)
async def save_cat_emoji(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    eid = (m.text or "").strip()
    if not eid.isdigit():
        return await m.answer("Enter numeric emoji ID.")
    cat = (await state.get_data())['emoji_cat']
    set_setting(f"cat_emoji_{cat}", eid)
    await m.answer("Category emoji saved!", reply_markup=admin_kb(), parse_mode='HTML')
    await state.clear()


@dp.callback_query(F.data == "admin_set_panel_emojis")
async def admin_set_panel_emojis(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    await call.answer()
    await safe_edit_message(call, "Send <code>PanelName EmojiID</code>:", admin_back_kb())
    await state.set_state(AdminStates.wait_for_panel_emoji_id)


@dp.message(AdminStates.wait_for_panel_emoji_id)
async def save_panel_emoji(m: Message, state: FSMContext):
    if m.from_user.id != ADMIN_ID:
        return
    parts = (m.text or "").strip().split()
    if len(parts) < 2 or not parts[-1].isdigit():
        return await m.answer("Format: <code>PanelName EmojiID</code>", parse_mode='HTML')
    eid = parts[-1]
    pname = " ".join(parts[:-1])
    set_setting(f"panel_emoji_{pname}", eid)
    await m.answer(f"Panel emoji saved for <b>{html.escape(pname)}</b>!", reply_markup=admin_kb(), parse_mode='HTML')
    await state.clear()


# ==============================================================================
# 25. WEB SERVER (HEALTH CHECK) & ENTRY POINT
# ==============================================================================
async def health_check(request):
    return web.Response(text="OK")


async def start_web_server():
    app = web.Application()
    app.router.add_get("/", health_check)
    app.router.add_get("/health", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info(f"Healthcheck server running on port {port}")


async def main():
    init_db()
    migrate_categories()
    await resolve_bot_username()
    await start_web_server()
    asyncio.create_task(auto_verify_task())

    try:
        await bot.delete_webhook(drop_pending_updates=False)
        logger.info("Starting polling...")
        await dp.start_polling(bot)
    finally:
        global _HTTP_SESSION
        if _HTTP_SESSION and not _HTTP_SESSION.closed:
            await _HTTP_SESSION.close()
        await bot.session.close()


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped.")

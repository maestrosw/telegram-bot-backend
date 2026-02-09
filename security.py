"""
Модуль безопасности - валидация данных
"""

import re
from typing import Dict, Any, Optional, Tuple


class DataValidator:
    """Валидация данных от пользователей"""
    
    @staticmethod
    def validate_phone(phone: str) -> bool:
        """Проверка телефона"""
        if not phone or len(phone) < 10 or len(phone) > 20:
            return False
        # Только цифры, +, -, (, ), пробелы
        pattern = r'^[\d\s\+\-\(\)]{10,20}$'
        return bool(re.match(pattern, phone))
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """Проверка email"""
        if not email or len(email) > 255:
            return False
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))
    
    @staticmethod
    def validate_name(name: str) -> bool:
        """Проверка имени (без SQL-инъекций)"""
        if not name or len(name) < 2 or len(name) > 100:
            return False
        # Только буквы, пробелы, дефисы
        pattern = r'^[a-zA-Zа-яА-ЯёЁ\s\-]{2,100}$'
        return bool(re.match(pattern, name))
    
    @staticmethod
    def sanitize_string(text: str, max_length: int = 500) -> str:
        """Очистка строки от опасных символов"""
        if not text:
            return ""
        
        # Удаление потенциально опасных символов
        dangerous_chars = ['<', '>', '{', '}', '|', '\\', '^', '~', '[', ']', '`']
        for char in dangerous_chars:
            text = text.replace(char, '')
        
        # Ограничение длины
        return text[:max_length].strip()
    
    @staticmethod
    def is_sql_safe(text: str) -> bool:
        """Проверка на SQL-инъекции"""
        if not text:
            return True
        
        dangerous_patterns = [
            r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|EXECUTE)\b)",
            r"(--|\*|;)",
            r"(\bOR\b.*=.*)",
            r"(\bAND\b.*=.*)",
            r"(union.*select)",
            r"(script.*>)",
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return False
        
        return True
    
    @staticmethod
    def validate_order_data(data: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """Полная валидация данных заказа"""
        try:
            # Проверка структуры данных
            required_fields = ['items', 'total', 'customer', 'delivery', 'payment']
            for field in required_fields:
                if field not in data:
                    return False, f"Отсутствует поле: {field}"
            
            # Проверка customer
            customer = data.get('customer', {})
            
            # Проверка имени
            if not customer.get('name'):
                return False, "Имя обязательно"
            
            if not DataValidator.validate_name(customer['name']):
                return False, "Некорректное имя (используйте только буквы)"
            
            if not DataValidator.is_sql_safe(customer['name']):
                return False, "Недопустимые символы в имени"
            
            # Проверка email
            if not customer.get('email'):
                return False, "Email обязателен"
            
            if not DataValidator.validate_email(customer['email']):
                return False, "Некорректный email"
            
            # Проверка телефона
            if not customer.get('phone'):
                return False, "Телефон обязателен"
            
            if not DataValidator.validate_phone(customer['phone']):
                return False, "Некорректный телефон"
            
            # Проверка items
            items = data.get('items', [])
            if not items or len(items) == 0:
                return False, "Корзина пустая"
            
            if len(items) > 50:
                return False, "Слишком много товаров (максимум 50)"
            
            # Проверка каждого товара
            for idx, item in enumerate(items):
                if not isinstance(item.get('quantity'), int) or item['quantity'] < 1:
                    return False, f"Некорректное количество товара #{idx+1}"
                
                if item['quantity'] > 1000:
                    return False, f"Слишком большое количество товара #{idx+1}"
                
                if not isinstance(item.get('price'), (int, float)) or item['price'] < 0:
                    return False, f"Некорректная цена товара #{idx+1}"
                
                if item['price'] > 1000000:
                    return False, f"Подозрительно высокая цена товара #{idx+1}"
            
            # Проверка суммы
            total = data.get('total', 0)
            if not isinstance(total, (int, float)) or total < 0:
                return False, "Некорректная общая сумма"
            
            if total > 10000000:
                return False, "Подозрительно большая сумма заказа"
            
            # Проверка расчета суммы
            calculated_total = sum(item['price'] * item['quantity'] for item in items)
            if abs(calculated_total - total) > 0.01:  # допуск на округление
                return False, "Сумма заказа не совпадает с расчетной"
            
            # Проверка способа доставки
            valid_delivery = ['pickup', 'minsk', 'belarus']
            if data['delivery'] not in valid_delivery:
                return False, "Некорректный способ доставки"
            
            # Проверка способа оплаты
            valid_payment = ['cash', 'card', 'invoice']
            if data['payment'] not in valid_payment:
                return False, "Некорректный способ оплаты"
            
            # Очистка комментария
            if 'comment' in customer:
                if not DataValidator.is_sql_safe(customer['comment']):
                    return False, "Недопустимые символы в комментарии"
                customer['comment'] = DataValidator.sanitize_string(customer['comment'], 1000)
            
            return True, None
            
        except Exception as e:
            return False, f"Ошибка валидации: {str(e)}"


class SecurityMiddleware:
    """Промежуточный слой безопасности"""
    
    @staticmethod
    def sanitize_html(text: str) -> str:
        """Защита от XSS атак"""
        import html
        
        # Экранирование HTML
        text = html.escape(text)
        
        # Удаление опасных тегов
        dangerous_tags = ['script', 'iframe', 'object', 'embed', 'form', 'svg']
        for tag in dangerous_tags:
            text = re.sub(f'<{tag}[^>]*>.*?</{tag}>', '', text, flags=re.IGNORECASE | re.DOTALL)
            text = re.sub(f'<{tag}[^>]*>', '', text, flags=re.IGNORECASE)
        
        return text
    
    @staticmethod
    def log_suspicious_activity(user_id: int, reason: str):
        """Логирование подозрительной активности"""
        import logging
        logger = logging.getLogger('security')
        logger.warning(f"🚨 SUSPICIOUS ACTIVITY - User {user_id}: {reason}")

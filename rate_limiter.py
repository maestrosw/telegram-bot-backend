"""
Защита от спама и DDoS атак - Rate Limiting
"""

import time
from collections import defaultdict
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class RateLimiter:
    """Защита от спама и DDoS"""
    
    def __init__(self):
        # Хранилище запросов: {user_id: [timestamp1, timestamp2, ...]}
        self.requests = defaultdict(list)
        # Заблокированные пользователи: {user_id: unblock_time}
        self.blocked_users = {}
        # Счётчик нарушений: {user_id: count}
        self.violations = defaultdict(int)
    
    def check_rate_limit(
        self, 
        user_id: int, 
        max_requests: int = 10, 
        window_seconds: int = 60,
        block_duration: int = 300  # 5 минут блокировки
    ) -> tuple[bool, str]:
        """
        Проверка лимита запросов
        
        Args:
            user_id: ID пользователя
            max_requests: Максимум запросов
            window_seconds: Временное окно в секундах
            block_duration: Длительность блокировки в секундах
        
        Returns:
            (allowed, message): True если разрешено, False если заблокировано
        """
        now = time.time()
        
        # Проверка временной блокировки
        if user_id in self.blocked_users:
            unblock_time = self.blocked_users[user_id]
            if now < unblock_time:
                remaining = int(unblock_time - now)
                return False, f"Вы временно заблокированы. Осталось {remaining} секунд."
            else:
                # Время блокировки истекло
                del self.blocked_users[user_id]
                self.violations[user_id] = 0
        
        # Очистка старых запросов
        self.requests[user_id] = [
            req_time for req_time in self.requests[user_id]
            if now - req_time < window_seconds
        ]
        
        # Проверка лимита
        if len(self.requests[user_id]) >= max_requests:
            # Превышение лимита
            self.violations[user_id] += 1
            
            # Блокировка при повторном нарушении
            if self.violations[user_id] >= 2:
                self.blocked_users[user_id] = now + block_duration
                logger.warning(f"🚨 User {user_id} blocked for {block_duration}s due to rate limit violations")
                return False, f"Слишком много попыток. Вы заблокированы на {block_duration // 60} минут."
            
            return False, f"Слишком много запросов. Подождите {window_seconds} секунд."
        
        # Добавление текущего запроса
        self.requests[user_id].append(now)
        return True, "OK"
    
    def check_order_rate_limit(self, user_id: int) -> tuple[bool, str]:
        """Специальная проверка для оформления заказов (более строгая)"""
        return self.check_rate_limit(
            user_id,
            max_requests=3,      # Максимум 3 заказа
            window_seconds=300,  # За 5 минут
            block_duration=600   # Блокировка на 10 минут
        )
    
    def unblock_user(self, user_id: int):
        """Разблокировка пользователя (для админов)"""
        if user_id in self.blocked_users:
            del self.blocked_users[user_id]
        self.violations[user_id] = 0
        logger.info(f"User {user_id} manually unblocked")
    
    def get_user_stats(self, user_id: int) -> dict:
        """Получить статистику пользователя"""
        now = time.time()
        recent_requests = [
            req for req in self.requests[user_id]
            if now - req < 3600  # За последний час
        ]
        
        return {
            'total_requests': len(self.requests[user_id]),
            'recent_requests': len(recent_requests),
            'violations': self.violations[user_id],
            'is_blocked': user_id in self.blocked_users,
            'unblock_time': self.blocked_users.get(user_id, 0)
        }
    
    def cleanup(self, max_age_seconds: int = 3600):
        """Очистка старых данных (запускать периодически)"""
        now = time.time()
        
        # Очистка старых запросов
        users_to_clean = list(self.requests.keys())
        for user_id in users_to_clean:
            self.requests[user_id] = [
                req for req in self.requests[user_id]
                if now - req < max_age_seconds
            ]
            
            # Удаление пустых записей
            if not self.requests[user_id]:
                del self.requests[user_id]
        
        # Очистка истекших блокировок
        expired_blocks = [
            user_id for user_id, unblock_time in self.blocked_users.items()
            if now >= unblock_time
        ]
        for user_id in expired_blocks:
            del self.blocked_users[user_id]


# Глобальный экземпляр rate limiter
rate_limiter = RateLimiter()

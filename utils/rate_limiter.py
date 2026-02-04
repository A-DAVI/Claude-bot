"""
Rate limiter para controlar frequência de requisições por usuário
"""
import time
from collections import defaultdict
from typing import Dict, List


class RateLimiter:
    """
    Implementa rate limiting com janela deslizante
    """

    def __init__(self, max_requests: int, time_window: int):
        """
        Args:
            max_requests: Número máximo de requisições permitidas
            time_window: Janela de tempo em segundos
        """
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests: Dict[int, List[float]] = defaultdict(list)

    def check_rate_limit(self, user_id: int) -> bool:
        """
        Verifica se usuário está dentro do limite de requisições

        Args:
            user_id: ID do usuário

        Returns:
            True se permitido, False se excedeu limite
        """
        now = time.time()

        # Remove requisições antigas (fora da janela de tempo)
        self.requests[user_id] = [
            req_time for req_time in self.requests[user_id]
            if now - req_time < self.time_window
        ]

        # Verifica se excedeu o limite
        if len(self.requests[user_id]) >= self.max_requests:
            return False

        # Registra nova requisição
        self.requests[user_id].append(now)
        return True

    def get_remaining_requests(self, user_id: int) -> int:
        """
        Retorna número de requisições restantes na janela atual

        Args:
            user_id: ID do usuário

        Returns:
            Número de requisições disponíveis
        """
        now = time.time()

        # Limpa requisições antigas
        self.requests[user_id] = [
            req_time for req_time in self.requests[user_id]
            if now - req_time < self.time_window
        ]

        return max(0, self.max_requests - len(self.requests[user_id]))

    def get_time_until_reset(self, user_id: int) -> float:
        """
        Retorna tempo em segundos até a próxima requisição ser permitida

        Args:
            user_id: ID do usuário

        Returns:
            Segundos até reset (0 se já pode fazer requisição)
        """
        now = time.time()

        # Limpa requisições antigas
        self.requests[user_id] = [
            req_time for req_time in self.requests[user_id]
            if now - req_time < self.time_window
        ]

        # Se está abaixo do limite, retorna 0
        if len(self.requests[user_id]) < self.max_requests:
            return 0.0

        # Retorna tempo até a requisição mais antiga sair da janela
        oldest_request = min(self.requests[user_id])
        time_until_reset = (oldest_request + self.time_window) - now
        return max(0.0, time_until_reset)

    def reset_user(self, user_id: int):
        """
        Reseta o contador de requisições de um usuário

        Args:
            user_id: ID do usuário
        """
        if user_id in self.requests:
            del self.requests[user_id]

    def reset_all(self):
        """Reseta todos os contadores"""
        self.requests.clear()

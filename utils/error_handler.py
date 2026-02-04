"""
Tratamento centralizado de erros
"""
from typing import Optional
import traceback


class BotError(Exception):
    """Exceção base para erros do bot"""
    pass


class AuthenticationError(BotError):
    """Erro de autenticação de usuário"""
    pass


class RateLimitError(BotError):
    """Erro quando rate limit é excedido"""
    pass


class ClaudeError(BotError):
    """Erro na comunicação com Claude Agent SDK"""
    pass


class TelegramError(BotError):
    """Erro na comunicação com Telegram"""
    pass


def format_error_message(error: Exception, user_friendly: bool = True) -> str:
    """
    Formata mensagem de erro para o usuário

    Args:
        error: Exceção capturada
        user_friendly: Se True, retorna mensagem amigável. Se False, retorna traceback completo

    Returns:
        Mensagem de erro formatada
    """
    if user_friendly:
        if isinstance(error, AuthenticationError):
            return "⛔ Você não tem permissão para usar este bot."

        elif isinstance(error, RateLimitError):
            return "⏳ Você está enviando mensagens muito rápido. Aguarde um momento."

        elif isinstance(error, ClaudeError):
            return f"❌ Erro ao processar com Claude: {str(error)}"

        elif isinstance(error, TelegramError):
            return f"❌ Erro de comunicação com Telegram: {str(error)}"

        else:
            return f"❌ Erro inesperado: {str(error)}"

    else:
        # Retorna traceback completo
        return ''.join(traceback.format_exception(type(error), error, error.__traceback__))


def get_error_summary(error: Exception) -> dict:
    """
    Retorna resumo estruturado do erro

    Args:
        error: Exceção capturada

    Returns:
        Dict com informações do erro
    """
    return {
        'type': type(error).__name__,
        'message': str(error),
        'traceback': traceback.format_exc()
    }

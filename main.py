"""
Ponto de entrada principal do Bot Telegram + Claude Agent SDK
"""
import asyncio
import signal
import sys
from bot.telegram_bot import TelegramBot
from utils.logger import setup_root_logger
from config.settings import settings

# Configura logging global
setup_root_logger(
    log_level=settings.log_level,
    log_file=settings.log_file
)

from utils.logger import get_logger

logger = get_logger(__name__)


async def main():
    """Função principal assíncrona"""
    logger.info("=" * 60)
    logger.info("🤖 Iniciando Bot Telegram + Claude Agent SDK")
    logger.info("=" * 60)

    bot = TelegramBot()

    try:
        # Inicia bot
        await bot.start()

        # Mantém rodando até ser interrompido
        # O polling roda em background via updater
        while True:
            await asyncio.sleep(1)

    except KeyboardInterrupt:
        logger.info("\n🛑 Interrompido pelo usuário (Ctrl+C)")

    except Exception as e:
        logger.error(f"❌ Erro fatal: {e}", exc_info=True)
        return 1

    finally:
        # Garante que bot seja parado
        try:
            await bot.stop()
        except Exception as e:
            logger.error(f"Erro durante cleanup final: {e}")

    logger.info("=" * 60)
    logger.info("👋 Bot encerrado com sucesso")
    logger.info("=" * 60)
    return 0


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except Exception as e:
        logger.error(f"Erro ao executar main: {e}", exc_info=True)
        sys.exit(1)

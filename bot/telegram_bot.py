"""
Bot Telegram principal
Inicializa e coordena todos os componentes
"""
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters
)
from typing import Dict, Any
from bot.handlers import TelegramHandlers
from agent.claude_client import ClaudeAgentClient
from agent.permission_manager import PermissionManager
from agent.session_manager import SessionManager
from config.settings import settings
from utils.logger import get_logger

logger = get_logger(__name__)


class TelegramBot:
    """
    Bot Telegram integrado com Claude Agent SDK
    Gerencia ciclo de vida e coordenação de componentes
    """

    def __init__(self):
        """Inicializa bot (sem conectar ainda)"""
        self.app: Optional[Application] = None
        self.handlers: Optional[TelegramHandlers] = None
        self.claude_client: Optional[ClaudeAgentClient] = None
        self.permission_manager: Optional[PermissionManager] = None
        self.session_manager: SessionManager = SessionManager()
        self._initialized = False

    async def send_confirmation_request(
        self,
        action_id: str,
        tool_name: str,
        tool_input: Dict[str, Any]
    ):
        """
        Envia mensagem de confirmação no Telegram com botões inline

        Args:
            action_id: ID único da ação pendente
            tool_name: Nome da ferramenta
            tool_input: Parâmetros da ferramenta
        """
        try:
            # Obtém contexto atual do permission_manager
            context = self.permission_manager._current_context
            chat_id = context.get('chat_id')

            if not chat_id:
                logger.error("chat_id não disponível no contexto!")
                return

            # Formata descrição da ação
            description = self.permission_manager.format_tool_description(
                tool_name,
                tool_input
            )

            # Cria teclado inline com botões Aprovar/Negar
            keyboard = [
                [
                    InlineKeyboardButton(
                        "✅ Aprovar",
                        callback_data=f"approve:{action_id}"
                    ),
                    InlineKeyboardButton(
                        "❌ Negar",
                        callback_data=f"deny:{action_id}"
                    )
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            # Mensagem de confirmação
            message_text = (
                f"🔐 *Confirmação Necessária*\n\n"
                f"{description}\n\n"
                f"Deseja permitir esta ação?"
            )

            # Envia para o chat do usuário
            await self.app.bot.send_message(
                chat_id=chat_id,
                text=message_text,
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )

            logger.info(f"Confirmação enviada para chat {chat_id}: {tool_name}")

        except Exception as e:
            logger.error(f"Erro ao enviar confirmação: {e}", exc_info=True)

    async def initialize(self):
        """Inicializa bot e todos os componentes"""
        if self._initialized:
            logger.debug("Bot já inicializado")
            return

        logger.info("Inicializando Telegram bot...")

        try:
            # Inicializa Permission Manager com callback de confirmação
            self.permission_manager = PermissionManager(
                send_confirmation_callback=self.send_confirmation_request
            )
            logger.debug("PermissionManager inicializado")

            # Inicializa Claude Client com permission callback
            self.claude_client = ClaudeAgentClient(
                permission_callback=self.permission_manager.permission_callback
            )
            await self.claude_client.initialize()
            logger.debug("ClaudeAgentClient inicializado")

            # Inicializa Handlers
            self.handlers = TelegramHandlers(
                claude_client=self.claude_client,
                permission_manager=self.permission_manager,
                session_manager=self.session_manager
            )
            logger.debug("TelegramHandlers inicializado")

            # Cria aplicação Telegram
            self.app = Application.builder().token(settings.telegram_token).build()
            logger.debug("Application criado")

            # Registra handlers de comandos
            self.app.add_handler(
                CommandHandler("start", self.handlers.start_command)
            )
            self.app.add_handler(
                CommandHandler("help", self.handlers.help_command)
            )
            self.app.add_handler(
                CommandHandler("reset", self.handlers.reset_command)
            )

            # Registra handler de mensagens de texto
            self.app.add_handler(
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    self.handlers.handle_message
                )
            )

            # Registra handler de callbacks (botões inline)
            self.app.add_handler(
                CallbackQueryHandler(self.handlers.handle_callback_query)
            )

            logger.info("✅ Telegram bot inicializado com sucesso!")
            logger.info(f"Modelo Claude: {settings.claude_model}")
            logger.info(f"Ferramentas permitidas: {', '.join(settings.allowed_tools)}")
            logger.info(f"Usuários autorizados: {len(settings.allowed_users) if settings.allowed_users else 'TODOS'}")

            self._initialized = True

        except Exception as e:
            logger.error(f"Erro ao inicializar bot: {e}", exc_info=True)
            raise

    async def start(self):
        """Inicia bot em modo polling"""
        if not self._initialized:
            await self.initialize()

        logger.info("🚀 Iniciando Telegram bot polling...")
        logger.info("Bot pronto para receber mensagens!")
        logger.info("Pressione Ctrl+C para parar\n")

        try:
            # Inicializa a aplicação
            await self.app.initialize()

            # Inicia polling do updater
            await self.app.updater.start_polling(
                allowed_updates=Update.ALL_TYPES,
                drop_pending_updates=True
            )

            # Inicia a aplicação
            await self.app.start()

            # Mantém rodando (retorna apenas quando parar)
            # O loop principal em main.py gerencia isso

        except Exception as e:
            logger.error(f"Erro durante polling: {e}", exc_info=True)
            raise

    async def stop(self):
        """Para bot e limpa recursos"""
        logger.info("Parando Telegram bot...")

        try:
            # Limpa ações pendentes
            if self.permission_manager:
                self.permission_manager.clear_all_pending()

            # Fecha conexão com Claude
            if self.claude_client:
                await self.claude_client.close()

            # Para aplicação
            if self.app:
                if self.app.running:
                    await self.app.stop()
                if self.app.updater.running:
                    await self.app.updater.stop()
                await self.app.shutdown()

            logger.info("✅ Telegram bot parado com sucesso")

        except Exception as e:
            logger.error(f"Erro ao parar bot: {e}", exc_info=True)

        finally:
            self._initialized = False

    async def __aenter__(self):
        """Context manager - entrada"""
        await self.initialize()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager - saída"""
        await self.stop()


# Importações opcionais (compatibilidade)
from typing import Optional

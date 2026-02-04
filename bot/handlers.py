"""
Handlers para comandos e mensagens do Telegram
"""
from telegram import Update
from telegram.ext import ContextTypes
from typing import TYPE_CHECKING
from utils.logger import get_logger
from utils.rate_limiter import RateLimiter
from utils.error_handler import format_error_message, AuthenticationError, RateLimitError
from config.settings import settings

if TYPE_CHECKING:
    from agent.claude_client import ClaudeAgentClient
    from agent.permission_manager import PermissionManager
    from agent.session_manager import SessionManager

logger = get_logger(__name__)


class TelegramHandlers:
    """
    Handlers para processar mensagens e comandos do Telegram
    """

    def __init__(
        self,
        claude_client: 'ClaudeAgentClient',
        permission_manager: 'PermissionManager',
        session_manager: 'SessionManager'
    ):
        """
        Args:
            claude_client: Cliente Claude Agent SDK
            permission_manager: Gerenciador de permissões
            session_manager: Gerenciador de sessões
        """
        self.claude_client = claude_client
        self.permission_manager = permission_manager
        self.session_manager = session_manager
        self.rate_limiter = RateLimiter(
            max_requests=settings.max_requests_per_minute,
            time_window=60
        )

    def _check_user_permission(self, user_id: int) -> bool:
        """
        Verifica se usuário está autorizado

        Args:
            user_id: ID do usuário do Telegram

        Returns:
            True se autorizado, False caso contrário
        """
        # Se lista vazia, permite todos (modo desenvolvimento)
        if not settings.allowed_users:
            logger.debug(f"Lista de usuários vazia - permitindo user {user_id}")
            return True

        is_allowed = user_id in settings.allowed_users
        logger.debug(f"Verificação de permissão para user {user_id}: {is_allowed}")
        return is_allowed

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler do comando /start"""
        user_id = update.effective_user.id
        user_name = update.effective_user.first_name

        logger.info(f"Comando /start recebido de {user_name} (ID: {user_id})")

        if not self._check_user_permission(user_id):
            await update.message.reply_text(
                "⛔ Você não tem permissão para usar este bot.\n\n"
                "Entre em contato com o administrador se acha que isso é um erro."
            )
            logger.warning(f"Acesso negado para user {user_id}")
            return

        welcome_message = (
            f"👋 Olá, {user_name}! Sou um bot integrado com Claude Agent SDK.\n\n"
            "🤖 Posso ajudá-lo com:\n"
            "📖 Leitura de arquivos\n"
            "✍️ Criação/edição de arquivos\n"
            "⚙️ Execução de comandos\n"
            "🔍 Buscas na web\n\n"
            "🔒 Por segurança, pedirei sua confirmação antes de executar qualquer ação.\n\n"
            "📚 Comandos disponíveis:\n"
            "/start - Mensagem de boas-vindas\n"
            "/help - Ajuda detalhada\n"
            "/reset - Reiniciar conversa\n\n"
            "💬 Envie uma mensagem para começar!"
        )

        await update.message.reply_text(welcome_message)

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler do comando /help"""
        user_id = update.effective_user.id

        if not self._check_user_permission(user_id):
            return

        help_text = (
            "🤖 *Bot Telegram + Claude Agent SDK*\n\n"
            "*Ferramentas disponíveis:*\n"
            f"• {', '.join(settings.allowed_tools)}\n\n"
            "*Comandos:*\n"
            "/start - Iniciar bot\n"
            "/help - Esta mensagem de ajuda\n"
            "/reset - Nova conversa (limpa contexto)\n\n"
            "*Como usar:*\n"
            "1️⃣ Envie sua pergunta ou pedido\n"
            "2️⃣ Aguarde processamento do Claude\n"
            "3️⃣ Aprove ações quando solicitado\n"
            "4️⃣ Receba resposta\n\n"
            "*Exemplos:*\n"
            "• _\"Leia o arquivo config.json\"_\n"
            "• _\"Liste os arquivos do diretório atual\"_\n"
            "• _\"Busque informações sobre Python async\"_\n\n"
            "*Segurança:*\n"
            "🔐 Todas as ações sensíveis requerem sua aprovação explícita.\n"
            "⏱️ Confirmações expiram em 5 minutos.\n"
            f"⏳ Limite: {settings.max_requests_per_minute} mensagens por minuto."
        )

        await update.message.reply_text(help_text, parse_mode='Markdown')

    async def reset_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler do comando /reset"""
        user_id = update.effective_user.id

        if not self._check_user_permission(user_id):
            return

        self.session_manager.clear_session(user_id)
        logger.info(f"Sessão reiniciada para user {user_id}")

        await update.message.reply_text(
            "🔄 Conversa reiniciada!\n\n"
            "Começando uma nova sessão. Contexto anterior foi limpo."
        )

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler de mensagens de texto do usuário"""
        user_id = update.effective_user.id
        chat_id = update.effective_chat.id
        message_text = update.message.text
        user_name = update.effective_user.first_name

        logger.info(f"Mensagem de {user_name} (ID: {user_id}): {message_text[:50]}...")

        try:
            # Verificação de permissão
            if not self._check_user_permission(user_id):
                raise AuthenticationError("Usuário não autorizado")

            # Rate limiting
            if not self.rate_limiter.check_rate_limit(user_id):
                remaining_time = self.rate_limiter.get_time_until_reset(user_id)
                raise RateLimitError(
                    f"Aguarde {int(remaining_time)} segundos antes de enviar outra mensagem."
                )

            # Envia indicador de digitação
            await context.bot.send_chat_action(chat_id=chat_id, action="typing")

            # Define contexto para o PermissionManager
            self.permission_manager.set_context(user_id, chat_id)

            # Obtém session_id se existir
            session_id = self.session_manager.get_session(user_id)
            logger.debug(f"Session ID para user {user_id}: {session_id or 'nova'}")

            # Query ao Claude
            response_text = ""
            message_count = 0

            async for message in self.claude_client.query(message_text, session_id):
                msg_type = message.get('type')

                # Resposta de texto
                if msg_type == 'text':
                    content = message.get('content', '')
                    response_text += content

                # Tool use (ferramenta sendo usada)
                elif msg_type == 'tool_use':
                    tool_name = message.get('tool_name', 'unknown')
                    logger.info(f"Claude usando ferramenta: {tool_name}")

                # Tool result (resultado da ferramenta)
                elif msg_type == 'tool_result':
                    tool_name = message.get('tool_name', 'unknown')
                    logger.info(f"Ferramenta {tool_name} executada")

                # Erro
                elif msg_type == 'error':
                    error_msg = message.get('error', 'Erro desconhecido')
                    response_text += f"\n\n❌ Erro: {error_msg}"
                    logger.error(f"Erro do Claude: {error_msg}")

                # Captura novo session_id
                elif msg_type == 'system' and message.get('subtype') == 'init':
                    new_session_id = message.get('session_id')
                    if new_session_id:
                        self.session_manager.set_session(user_id, new_session_id)
                        logger.info(f"Nova sessão criada: {new_session_id}")

                # Envia indicador de digitação periodicamente
                message_count += 1
                if message_count % 5 == 0:
                    await context.bot.send_chat_action(chat_id=chat_id, action="typing")

            # Limpa contexto do PermissionManager
            self.permission_manager.clear_context()

            # Envia resposta ao usuário
            if response_text:
                await self._send_long_message(update, response_text)
            else:
                await update.message.reply_text("✅ Processado com sucesso!")

        except AuthenticationError as e:
            await update.message.reply_text(format_error_message(e))
            logger.warning(f"Autenticação falhou para user {user_id}")

        except RateLimitError as e:
            await update.message.reply_text(format_error_message(e))
            logger.warning(f"Rate limit excedido para user {user_id}")

        except Exception as e:
            logger.error(f"Erro ao processar mensagem: {e}", exc_info=True)
            await update.message.reply_text(
                f"❌ Erro ao processar sua mensagem:\n{str(e)}\n\n"
                "Tente novamente ou use /reset para reiniciar."
            )

        finally:
            # Garante que contexto seja limpo
            self.permission_manager.clear_context()

    async def handle_callback_query(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler de callbacks de botões inline (Aprovar/Negar)"""
        query = update.callback_query
        await query.answer()

        user_id = update.effective_user.id
        data = query.data  # Format: "approve:{action_id}" ou "deny:{action_id}"

        logger.info(f"Callback recebido de user {user_id}: {data}")

        try:
            # Parse callback_data
            if ':' not in data:
                logger.error(f"Callback data inválido: {data}")
                await query.edit_message_text(
                    "❌ Erro: formato de callback inválido."
                )
                return

            action, action_id = data.split(':', 1)

            # Verifica se ação ainda está pendente
            pending_action = self.permission_manager.get_pending_action(action_id)
            if not pending_action:
                await query.edit_message_text(
                    "⏱️ Esta solicitação expirou ou já foi processada."
                )
                logger.debug(f"Ação {action_id} não encontrada ou expirada")
                return

            # Processa decisão
            if action == 'approve':
                success = await self.permission_manager.approve_action(action_id)
                if success:
                    await query.edit_message_text(
                        f"✅ *Ação aprovada!*\n\n{query.message.text}",
                        parse_mode='Markdown'
                    )
                    logger.info(f"Ação {action_id} aprovada por user {user_id}")
                else:
                    await query.edit_message_text(
                        "⚠️ Não foi possível aprovar esta ação."
                    )

            elif action == 'deny':
                success = await self.permission_manager.deny_action(action_id)
                if success:
                    await query.edit_message_text(
                        f"❌ *Ação negada.*\n\n{query.message.text}",
                        parse_mode='Markdown'
                    )
                    logger.info(f"Ação {action_id} negada por user {user_id}")
                else:
                    await query.edit_message_text(
                        "⚠️ Não foi possível negar esta ação."
                    )

            else:
                logger.error(f"Ação desconhecida: {action}")
                await query.edit_message_text(
                    f"❌ Erro: ação desconhecida '{action}'"
                )

        except Exception as e:
            logger.error(f"Erro ao processar callback: {e}", exc_info=True)
            await query.edit_message_text(
                f"❌ Erro ao processar sua decisão: {str(e)}"
            )

    async def _send_long_message(self, update: Update, text: str):
        """
        Envia mensagem longa, dividindo em múltiplas mensagens se necessário

        Args:
            update: Update do Telegram
            text: Texto a enviar (pode ser longo)
        """
        # Telegram limita mensagens a 4096 caracteres
        max_length = 4000  # Margem de segurança

        if len(text) <= max_length:
            await update.message.reply_text(text)
        else:
            # Divide em chunks
            chunks = []
            current_chunk = ""

            for line in text.split('\n'):
                if len(current_chunk) + len(line) + 1 <= max_length:
                    current_chunk += line + '\n'
                else:
                    if current_chunk:
                        chunks.append(current_chunk)
                    current_chunk = line + '\n'

            if current_chunk:
                chunks.append(current_chunk)

            # Envia cada chunk
            for i, chunk in enumerate(chunks):
                prefix = f"📄 Parte {i + 1}/{len(chunks)}\n\n" if len(chunks) > 1 else ""
                await update.message.reply_text(prefix + chunk)

            logger.info(f"Mensagem longa dividida em {len(chunks)} partes")

"""
Gerenciador de permissões - Modo "ask"
Intercepta solicitações de ferramentas e solicita aprovação do usuário
"""
import asyncio
import uuid
from typing import Dict, Optional, Callable, Any
from dataclasses import dataclass
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class PendingAction:
    """Representa uma ação pendente de aprovação do usuário"""
    action_id: str
    tool_name: str
    tool_input: Dict[str, Any]
    user_id: int
    chat_id: int
    created_at: float
    future: asyncio.Future


class PermissionManager:
    """
    Gerencia solicitações de permissão para uso de ferramentas
    Implementa modo "ask" com confirmação via Telegram
    """

    def __init__(self, send_confirmation_callback: Callable):
        """
        Args:
            send_confirmation_callback: Função async para enviar confirmação no Telegram
                Assinatura: async def(action_id, tool_name, tool_input)
        """
        self.pending_actions: Dict[str, PendingAction] = {}
        self.send_confirmation = send_confirmation_callback
        self._lock = asyncio.Lock()
        self._current_context: Dict[str, Any] = {}

    def set_context(self, user_id: int, chat_id: int):
        """
        Define contexto do usuário atual para a thread

        Args:
            user_id: ID do usuário do Telegram
            chat_id: ID do chat do Telegram
        """
        self._current_context = {
            'user_id': user_id,
            'chat_id': chat_id
        }
        logger.debug(f"Contexto definido: user_id={user_id}, chat_id={chat_id}")

    def clear_context(self):
        """Limpa o contexto atual"""
        self._current_context.clear()

    async def permission_callback(self, tool_name: str, tool_input: Dict[str, Any]) -> Dict[str, str]:
        """
        Callback chamado pelo Claude Agent SDK quando precisa usar uma ferramenta

        Args:
            tool_name: Nome da ferramenta (Read, Write, Bash, WebSearch, etc)
            tool_input: Parâmetros da ferramenta

        Returns:
            Dict com 'decision': 'allow' ou 'deny'
        """
        logger.info(f"Permissão solicitada para ferramenta: {tool_name}")
        logger.debug(f"Parâmetros da ferramenta: {tool_input}")

        # Obtém contexto atual
        user_id = self._current_context.get('user_id', 0)
        chat_id = self._current_context.get('chat_id', 0)

        if not user_id or not chat_id:
            logger.error("Contexto não definido! Negando permissão.")
            return {'decision': 'deny'}

        # Gera ID único para esta ação
        action_id = str(uuid.uuid4())

        # Cria Future para aguardar decisão do usuário
        decision_future = asyncio.get_event_loop().create_future()

        # Armazena ação pendente
        pending_action = PendingAction(
            action_id=action_id,
            tool_name=tool_name,
            tool_input=tool_input,
            user_id=user_id,
            chat_id=chat_id,
            created_at=asyncio.get_event_loop().time(),
            future=decision_future
        )

        async with self._lock:
            self.pending_actions[action_id] = pending_action

        try:
            # Envia mensagem de confirmação no Telegram
            await self.send_confirmation(
                action_id=action_id,
                tool_name=tool_name,
                tool_input=tool_input
            )

            # Aguarda decisão do usuário (timeout de 5 minutos)
            decision = await asyncio.wait_for(decision_future, timeout=300.0)
            logger.info(f"Decisão do usuário para {action_id}: {decision}")
            return {'decision': decision}

        except asyncio.TimeoutError:
            logger.warning(f"Timeout aguardando decisão para action {action_id}")
            return {'decision': 'deny'}

        except Exception as e:
            logger.error(f"Erro no permission_callback: {e}", exc_info=True)
            return {'decision': 'deny'}

        finally:
            # Remove ação pendente
            async with self._lock:
                self.pending_actions.pop(action_id, None)

    async def approve_action(self, action_id: str) -> bool:
        """
        Aprova uma ação pendente

        Args:
            action_id: ID da ação

        Returns:
            True se ação foi aprovada, False se não encontrada ou já processada
        """
        async with self._lock:
            action = self.pending_actions.get(action_id)
            if action and not action.future.done():
                action.future.set_result('allow')
                logger.info(f"Ação {action_id} aprovada: {action.tool_name}")
                return True
            else:
                logger.warning(f"Tentativa de aprovar ação inexistente ou já processada: {action_id}")
                return False

    async def deny_action(self, action_id: str) -> bool:
        """
        Nega uma ação pendente

        Args:
            action_id: ID da ação

        Returns:
            True se ação foi negada, False se não encontrada ou já processada
        """
        async with self._lock:
            action = self.pending_actions.get(action_id)
            if action and not action.future.done():
                action.future.set_result('deny')
                logger.info(f"Ação {action_id} negada: {action.tool_name}")
                return True
            else:
                logger.warning(f"Tentativa de negar ação inexistente ou já processada: {action_id}")
                return False

    def get_pending_action(self, action_id: str) -> Optional[PendingAction]:
        """
        Retorna informações de uma ação pendente

        Args:
            action_id: ID da ação

        Returns:
            PendingAction se encontrada, None caso contrário
        """
        return self.pending_actions.get(action_id)

    def format_tool_description(self, tool_name: str, tool_input: Dict[str, Any]) -> str:
        """
        Formata descrição amigável da ferramenta para o usuário

        Args:
            tool_name: Nome da ferramenta
            tool_input: Parâmetros da ferramenta

        Returns:
            String formatada com descrição amigável
        """
        descriptions = {
            'Read': lambda inp: f"📖 Ler arquivo: `{inp.get('file_path', 'N/A')}`",
            'Write': lambda inp: f"✍️ Criar/Escrever arquivo: `{inp.get('file_path', 'N/A')}`",
            'Edit': lambda inp: f"✏️ Editar arquivo: `{inp.get('file_path', 'N/A')}`",
            'Bash': lambda inp: f"⚙️ Executar comando: `{inp.get('command', 'N/A')}`",
            'WebSearch': lambda inp: f"🔍 Buscar na web: `{inp.get('query', 'N/A')}`",
            'WebFetch': lambda inp: f"🌐 Acessar URL: `{inp.get('url', 'N/A')}`",
            'Glob': lambda inp: f"📁 Buscar arquivos: `{inp.get('pattern', 'N/A')}`",
            'Grep': lambda inp: f"🔎 Buscar em conteúdo: `{inp.get('pattern', 'N/A')}`",
        }

        formatter = descriptions.get(tool_name)
        if formatter:
            try:
                return formatter(tool_input)
            except Exception as e:
                logger.warning(f"Erro ao formatar descrição de {tool_name}: {e}")

        # Fallback: descrição genérica
        return f"🔧 {tool_name}: {tool_input}"

    def get_pending_count(self) -> int:
        """Retorna número de ações pendentes"""
        return len(self.pending_actions)

    def clear_all_pending(self):
        """
        Limpa todas as ações pendentes (negando todas)
        Útil para cleanup
        """
        count = 0
        for action in self.pending_actions.values():
            if not action.future.done():
                action.future.set_result('deny')
                count += 1

        self.pending_actions.clear()
        logger.info(f"Limpas {count} ações pendentes")

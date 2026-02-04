"""
Cliente para integração com Claude Agent SDK
Gerencia comunicação com Claude e streaming de respostas
"""
import asyncio
import os
from typing import AsyncIterator, Optional, Callable, Dict, Any
from utils.logger import get_logger
from config.settings import settings

logger = get_logger(__name__)

# Importa o SDK real
try:
    from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions
    from claude_agent_sdk import AssistantMessage, TextBlock, ToolUseBlock, ToolResultBlock
    from claude_agent_sdk import ResultMessage, SystemMessage
    HAS_SDK = True
    logger.info("Claude Agent SDK importado com sucesso")
except ImportError as e:
    logger.warning(f"claude-agent-sdk não encontrado: {e}")
    logger.warning("Bot funcionará em modo mock. Instale com: pip install claude-agent-sdk")
    HAS_SDK = False


class ClaudeAgentClient:
    """
    Cliente para Claude Agent SDK
    Abstrai a comunicação com o Claude e gerencia sessões
    """

    def __init__(self, permission_callback: Optional[Callable] = None):
        """
        Args:
            permission_callback: Callback para solicitar permissões (can_use_tool)
        """
        self.permission_callback = permission_callback
        self.client: Optional[Any] = None
        self.current_session_id: Optional[str] = None
        self._initialized = False

    async def initialize(self):
        """Inicializa o cliente Claude Agent SDK"""
        if self._initialized:
            logger.debug("Cliente Claude já inicializado")
            return

        try:
            if not HAS_SDK:
                logger.warning("SDK não disponível - rodando em modo mock")
                self.client = None
                self._initialized = True
                return

            # Configuração do cliente SDK usando ClaudeAgentOptions
            options = ClaudeAgentOptions(
                # API Key é lida de variável de ambiente ANTHROPIC_API_KEY
                model=settings.claude_model,
                allowed_tools=settings.allowed_tools,
                permission_mode=settings.permission_mode,
                can_use_tool=self.permission_callback if self.permission_callback else None,
            )

            # Cria cliente
            self.client = ClaudeSDKClient(options=options)

            # Conecta ao Claude
            await self.client.connect()

            self._initialized = True
            logger.info("✅ Cliente Claude Agent SDK inicializado com sucesso")
            logger.info(f"Modelo: {settings.claude_model}")
            logger.info(f"Ferramentas: {', '.join(settings.allowed_tools)}")

        except Exception as e:
            logger.error(f"❌ Erro ao inicializar Claude Agent SDK: {e}", exc_info=True)
            raise

    async def query(
        self,
        prompt: str,
        session_id: Optional[str] = None
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        Envia query para Claude e retorna stream de respostas

        Args:
            prompt: Mensagem do usuário
            session_id: ID da sessão para continuar conversa (opcional)

        Yields:
            Dict com mensagens do Claude:
                - type: 'text', 'tool_use', 'tool_result', 'error', 'result'
                - content: conteúdo da mensagem
                - tool_name: nome da ferramenta (se type='tool_use')
                - session_id: ID da sessão
        """
        if not self._initialized:
            await self.initialize()

        if not HAS_SDK or not self.client:
            # Modo mock para desenvolvimento/testes
            logger.warning("⚠️ Usando resposta mock (SDK não disponível)")
            yield {
                'type': 'text',
                'content': (
                    f"[MODO MOCK]\n\n"
                    f"Recebi sua mensagem: {prompt}\n\n"
                    f"⚠️ O Claude Agent SDK não está disponível.\n"
                    f"Instale com: pip install claude-agent-sdk\n\n"
                    f"Depois configure a variável de ambiente:\n"
                    f"ANTHROPIC_API_KEY=sua-api-key"
                )
            }
            # Simula session_id
            self.current_session_id = "mock-session-123"
            return

        try:
            logger.info(f"📤 Enviando query para Claude (session: {session_id or 'nova'})")
            logger.debug(f"Prompt: {prompt[:100]}...")

            # Envia query ao SDK
            await self.client.query(prompt, session_id=session_id or "default")

            # Processa stream de respostas usando receive_response()
            async for message in self.client.receive_response():

                # SystemMessage: contém metadata do sistema
                if isinstance(message, SystemMessage):
                    if message.subtype == 'init' and 'session_id' in message.data:
                        self.current_session_id = message.data['session_id']
                        logger.info(f"🆔 Nova sessão iniciada: {self.current_session_id}")
                    continue  # Não envia para o usuário

                # ResultMessage: mensagem final com estatísticas
                elif isinstance(message, ResultMessage):
                    self.current_session_id = message.session_id
                    logger.info(f"✅ Query concluída em {message.duration_ms}ms")
                    logger.debug(f"Turnos: {message.num_turns}, Custo: ${message.total_cost_usd or 0:.4f}")

                    yield {
                        'type': 'result',
                        'session_id': message.session_id,
                        'duration_ms': message.duration_ms,
                        'num_turns': message.num_turns,
                        'total_cost_usd': message.total_cost_usd,
                        'is_error': message.is_error
                    }

                # AssistantMessage: resposta do Claude
                elif isinstance(message, AssistantMessage):
                    for block in message.content:

                        # Bloco de texto
                        if isinstance(block, TextBlock):
                            logger.debug(f"💬 Texto: {block.text[:50]}...")
                            yield {
                                'type': 'text',
                                'content': block.text
                            }

                        # Uso de ferramenta
                        elif isinstance(block, ToolUseBlock):
                            logger.info(f"🔧 Tool use: {block.name}")
                            logger.debug(f"Input: {block.input}")
                            yield {
                                'type': 'tool_use',
                                'tool_name': block.name,
                                'tool_input': block.input,
                                'tool_use_id': block.id
                            }

                        # Resultado de ferramenta
                        elif isinstance(block, ToolResultBlock):
                            logger.info(f"✔️ Tool result: {block.tool_use_id}")
                            yield {
                                'type': 'tool_result',
                                'tool_use_id': block.tool_use_id,
                                'content': block.content,
                                'is_error': block.is_error or False
                            }

        except asyncio.CancelledError:
            logger.info("🛑 Query cancelada pelo usuário")
            raise

        except Exception as e:
            logger.error(f"❌ Erro na query ao Claude: {e}", exc_info=True)
            yield {
                'type': 'error',
                'error': str(e)
            }

    async def close(self):
        """Fecha conexão com Claude"""
        if self.client and hasattr(self.client, 'disconnect'):
            try:
                await self.client.disconnect()
                logger.info("👋 Conexão com Claude fechada")
            except Exception as e:
                logger.error(f"Erro ao fechar conexão: {e}")

        self._initialized = False
        self.client = None

    def get_session_id(self) -> Optional[str]:
        """
        Retorna session_id atual

        Returns:
            session_id ou None
        """
        return self.current_session_id

    async def __aenter__(self):
        """Context manager - entrada"""
        await self.initialize()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager - saída"""
        await self.close()

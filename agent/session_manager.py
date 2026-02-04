"""
Gerenciador de sessões por usuário
Mapeia user_id do Telegram para session_id do Claude
"""
import json
import os
from typing import Dict, Optional
from utils.logger import get_logger

logger = get_logger(__name__)


class SessionManager:
    """
    Gerencia sessões de conversação por usuário
    Persiste session_ids em arquivo JSON
    """

    def __init__(self, storage_path: str = "storage/sessions.json"):
        """
        Args:
            storage_path: Caminho do arquivo de persistência
        """
        self.storage_path = storage_path
        self.sessions: Dict[int, str] = {}
        self._load_sessions()

    def _load_sessions(self):
        """Carrega sessões do arquivo de persistência"""
        if os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # Converte keys de string para int
                    self.sessions = {int(k): v for k, v in data.items()}
                logger.info(f"Carregadas {len(self.sessions)} sessões de {self.storage_path}")
            except Exception as e:
                logger.error(f"Erro ao carregar sessões: {e}", exc_info=True)
                self.sessions = {}
        else:
            logger.info(f"Arquivo de sessões não encontrado: {self.storage_path}")
            self.sessions = {}

    def _save_sessions(self):
        """Persiste sessões em arquivo JSON"""
        try:
            # Cria diretório se não existir
            os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)

            with open(self.storage_path, 'w', encoding='utf-8') as f:
                json.dump(self.sessions, f, indent=2)
            logger.debug(f"Sessões salvas em {self.storage_path}")
        except Exception as e:
            logger.error(f"Erro ao salvar sessões: {e}", exc_info=True)

    def get_session(self, user_id: int) -> Optional[str]:
        """
        Retorna session_id do usuário

        Args:
            user_id: ID do usuário do Telegram

        Returns:
            session_id se existir, None caso contrário
        """
        session_id = self.sessions.get(user_id)
        if session_id:
            logger.debug(f"Session encontrada para user {user_id}: {session_id}")
        else:
            logger.debug(f"Nenhuma session encontrada para user {user_id}")
        return session_id

    def set_session(self, user_id: int, session_id: str):
        """
        Define session_id para usuário

        Args:
            user_id: ID do usuário do Telegram
            session_id: ID da sessão do Claude
        """
        self.sessions[user_id] = session_id
        self._save_sessions()
        logger.info(f"Session atualizada para user {user_id}: {session_id}")

    def clear_session(self, user_id: int):
        """
        Remove sessão do usuário

        Args:
            user_id: ID do usuário do Telegram
        """
        if user_id in self.sessions:
            old_session = self.sessions.pop(user_id)
            self._save_sessions()
            logger.info(f"Session removida para user {user_id}: {old_session}")
        else:
            logger.debug(f"Nenhuma session para remover do user {user_id}")

    def clear_all_sessions(self):
        """Remove todas as sessões"""
        count = len(self.sessions)
        self.sessions.clear()
        self._save_sessions()
        logger.info(f"Todas as {count} sessões foram removidas")

    def get_all_sessions(self) -> Dict[int, str]:
        """
        Retorna todas as sessões

        Returns:
            Dict mapeando user_id para session_id
        """
        return self.sessions.copy()

    def has_session(self, user_id: int) -> bool:
        """
        Verifica se usuário tem sessão ativa

        Args:
            user_id: ID do usuário

        Returns:
            True se tem sessão, False caso contrário
        """
        return user_id in self.sessions

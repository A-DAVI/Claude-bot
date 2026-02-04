"""
Configurações do Bot Telegram + Claude Agent SDK
Carrega variáveis de ambiente e valida configurações
"""
import os
from typing import List
from dotenv import load_dotenv

# Carrega variáveis de ambiente do arquivo .env
load_dotenv()


class Settings:
    """Configurações da aplicação (sem Pydantic para evitar problemas de parsing)"""

    def __init__(self):
        # Telegram
        self.telegram_token: str = os.getenv('TELEGRAM_BOT_TOKEN', '')
        if not self.telegram_token:
            raise ValueError("TELEGRAM_BOT_TOKEN é obrigatório no arquivo .env")

        # Parse ALLOWED_USER_IDS
        user_ids_str = os.getenv('ALLOWED_USER_IDS', '')
        self.allowed_users: List[int] = []
        if user_ids_str.strip():
            try:
                self.allowed_users = [int(uid.strip()) for uid in user_ids_str.split(',') if uid.strip()]
            except ValueError as e:
                print(f"AVISO: Erro ao fazer parse de ALLOWED_USER_IDS: {e}")
                self.allowed_users = []

        # Anthropic/Claude
        self.anthropic_api_key: str = os.getenv('ANTHROPIC_API_KEY', '')
        self.claude_model: str = os.getenv('CLAUDE_MODEL', 'claude-sonnet-4-5')

        # Parse ALLOWED_TOOLS
        tools_str = os.getenv('ALLOWED_TOOLS', 'Read,Write,Bash,WebSearch')
        self.allowed_tools: List[str] = []
        if tools_str.strip():
            self.allowed_tools = [tool.strip() for tool in tools_str.split(',') if tool.strip()]
        else:
            self.allowed_tools = ['Read', 'Write', 'Bash', 'WebSearch']

        # Security
        self.permission_mode: str = os.getenv('PERMISSION_MODE', 'default')
        self.max_bash_timeout: int = int(os.getenv('MAX_BASH_TIMEOUT', '30'))

        # Rate Limiting
        self.max_requests_per_minute: int = int(os.getenv('MAX_REQUESTS_PER_MINUTE', '10'))

        # Logging
        self.log_level: str = os.getenv('LOG_LEVEL', 'INFO').upper()
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if self.log_level not in valid_levels:
            print(f"AVISO: LOG_LEVEL inválido '{self.log_level}', usando 'INFO'")
            self.log_level = 'INFO'

        self.log_file: str = os.getenv('LOG_FILE', 'logs/bot.log')

    def __repr__(self):
        return f"Settings(model={self.claude_model}, tools={len(self.allowed_tools)}, users={len(self.allowed_users)})"


# Instância global de settings
try:
    settings = Settings()
except Exception as e:
    print(f"ERRO ao carregar configurações: {e}")
    print("Certifique-se de que o arquivo .env existe e está configurado corretamente.")
    raise

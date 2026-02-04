# Bot Telegram + Claude Agent SDK

Bot Telegram integrado com Claude Agent SDK, permitindo interação com Claude através do Telegram com modo de confirmação para ações sensíveis.

## Funcionalidades

- 📖 Leitura de arquivos
- ✍️ Criação/edição de arquivos
- ⚙️ Execução de comandos shell
- 🔍 Busca na web
- 🔒 Modo "ask" - confirmação antes de executar ações
- 💬 Conversação contextual persistente
- ⏱️ Rate limiting por usuário
- 📊 Logs detalhados

## Pré-requisitos

- Python 3.10+
- Token do Bot Telegram (@BotFather)
- API Key da Anthropic

## Instalação

### 1. Clonar ou baixar o projeto

```bash
cd c:\PROJETOS.DAVI\Claude-bot
```

### 2. Criar ambiente virtual

```bash
# Windows (cmd)
python -m venv venv
venv\Scripts\activate.bat

# Windows (PowerShell)
python -m venv venv
venv\Scripts\Activate.ps1
```

### 3. Instalar dependências

```bash
pip install -r requirements.txt
```

### 4. Configurar variáveis de ambiente

```bash
# Copie o arquivo de exemplo
copy .env.example .env

# Edite o arquivo .env e preencha suas credenciais
```

### 5. Criar diretórios necessários

```bash
mkdir logs storage
```

### 6. Validar instalação

```bash
python setup.py
```

## Configuração

### Obter Token do Telegram

1. Abra o Telegram
2. Busque por `@BotFather`
3. Envie `/newbot`
4. Siga as instruções para escolher nome e username
5. Copie o token fornecido

### Obter seu User ID

1. Busque por `@userinfobot` no Telegram
2. Envie `/start`
3. Copie o ID fornecido

### Arquivo .env

Edite o arquivo `.env` e preencha com suas credenciais:

```env
TELEGRAM_BOT_TOKEN=seu_token_aqui
ALLOWED_USER_IDS=seu_user_id_aqui
ANTHROPIC_API_KEY=sua_api_key_aqui
ALLOWED_TOOLS=Read,Write,Bash,WebSearch
```

## Uso

### Iniciar o Bot

```bash
# Certifique-se de que o ambiente virtual está ativado
venv\Scripts\activate.bat

# Inicie o bot
python main.py
```

### Comandos do Bot

- `/start` - Iniciar bot e ver mensagem de boas-vindas
- `/help` - Ver ajuda e documentação
- `/reset` - Reiniciar conversa (limpa contexto)

### Exemplo de Uso

1. **Leitura de arquivo:**
   ```
   Você: Leia o arquivo config.json
   Bot: [Solicita aprovação com botões]
   Você: [Clica em "✅ Aprovar"]
   Bot: [Retorna conteúdo do arquivo]
   ```

2. **Execução de comando:**
   ```
   Você: Liste os arquivos do diretório atual
   Bot: [Solicita aprovação para executar 'dir']
   Você: [Aprova]
   Bot: [Retorna listagem de arquivos]
   ```

3. **Busca na web:**
   ```
   Você: Busque informações sobre Python async
   Bot: [Solicita aprovação para WebSearch]
   Você: [Aprova]
   Bot: [Retorna resultados da busca]
   ```

## Estrutura do Projeto

```
Claude-bot/
├── main.py              # Ponto de entrada
├── setup.py             # Script de validação
├── config/              # Configurações
│   └── settings.py      # Carregamento de variáveis de ambiente
├── bot/                 # Lógica do Telegram
│   ├── telegram_bot.py  # Classe principal do bot
│   └── handlers.py      # Handlers de mensagens e comandos
├── agent/               # Cliente Claude SDK
│   ├── claude_client.py      # Cliente Claude Agent SDK
│   ├── permission_manager.py # Sistema de confirmação
│   └── session_manager.py    # Gerenciamento de sessões
├── utils/               # Utilitários
│   ├── logger.py        # Sistema de logs
│   ├── rate_limiter.py  # Rate limiting
│   └── error_handler.py # Tratamento de erros
└── storage/             # Persistência
    └── sessions.json    # Sessões dos usuários
```

## Segurança

### Autenticação
- Lista de usuários autorizados via `ALLOWED_USER_IDS`
- Validação em cada mensagem recebida

### Modo "Ask"
- Todas as ações requerem confirmação explícita
- Botões inline "Aprovar" e "Negar"
- Timeout de 5 minutos (nega automaticamente)

### Rate Limiting
- Limite configurável de mensagens por minuto
- Proteção contra spam

### Logs de Auditoria
- Todas as ações registradas em `logs/bot.log`
- Inclui: user_id, ferramenta, parâmetros, decisão

### Isolamento de Sessões
- Cada usuário tem contexto próprio
- Não há compartilhamento entre usuários

## Troubleshooting

### Bot não responde

1. Verifique se o token está correto no `.env`
2. Verifique os logs em `logs/bot.log`
3. Confirme que seu `user_id` está em `ALLOWED_USER_IDS`

### Erro ao instalar dependências

```bash
# Atualize o pip
pip install --upgrade pip

# Tente instalar novamente
pip install -r requirements.txt
```

### Erro de permissão

- Adicione seu `user_id` em `ALLOWED_USER_IDS` no arquivo `.env`
- Reinicie o bot

### "This event loop is already running"

- Certifique-se de usar `asyncio.run()` apenas uma vez
- Não misture event loops

## Desenvolvimento

### Executar Testes

```bash
# Testes unitários
pytest tests/ -v

# Teste de instalação
python tests/test_installation.py
```

### Estrutura de Logs

Os logs são gravados em:
- Console: output colorido
- Arquivo: `logs/bot.log` (rotação automática)

Níveis de log:
- `DEBUG`: Detalhes de execução
- `INFO`: Operações normais
- `WARNING`: Avisos
- `ERROR`: Erros
- `CRITICAL`: Erros críticos

## Melhorias Futuras

- [ ] Banco de dados (SQLite/PostgreSQL)
- [ ] Webhooks ao invés de polling
- [ ] Docker container
- [ ] Dashboard web de administração
- [ ] Suporte a múltiplos idiomas
- [ ] Modo sandbox com Docker
- [ ] Métricas e monitoramento

## Licença

MIT

## Suporte

Para issues e dúvidas:
1. Verifique os logs em `logs/bot.log`
2. Consulte a seção Troubleshooting
3. Abra uma issue no repositório

## Contribuindo

Contribuições são bem-vindas! Por favor:
1. Fork o projeto
2. Crie uma branch para sua feature
3. Commit suas mudanças
4. Push para a branch
5. Abra um Pull Request

"""
Script de validação e setup do Bot Telegram + Claude Agent SDK
Verifica se todas as dependências e configurações estão corretas
"""
import os
import sys


def print_header(text: str):
    """Imprime header formatado"""
    print(f"\n{'=' * 60}")
    print(f"  {text}")
    print(f"{'=' * 60}\n")


def print_check(passed: bool, message: str):
    """Imprime resultado de verificação"""
    icon = "[OK]" if passed else "[ERRO]"
    print(f"{icon} {message}")


def check_python_version():
    """Verifica versão do Python"""
    print_header("Verificando versão do Python")

    required_version = (3, 10)
    current_version = sys.version_info[:2]

    if current_version >= required_version:
        print_check(True, f"Python {current_version[0]}.{current_version[1]} instalado")
        return True
    else:
        print_check(False, f"Python {current_version[0]}.{current_version[1]} encontrado")
        print(f"   Versão mínima requerida: Python {required_version[0]}.{required_version[1]}")
        return False


def check_env_file():
    """Verifica se arquivo .env existe"""
    print_header("Verificando arquivo .env")

    if os.path.exists('.env'):
        print_check(True, "Arquivo .env encontrado")

        # Verifica se tem as variáveis essenciais
        try:
            from dotenv import load_dotenv
            load_dotenv()

            required_vars = [
                'TELEGRAM_BOT_TOKEN',
                'ANTHROPIC_API_KEY'
            ]

            all_present = True
            for var in required_vars:
                value = os.getenv(var)
                if value:
                    # Mascara valores sensíveis
                    masked = value[:8] + "..." if len(value) > 8 else "***"
                    print_check(True, f"{var} configurado ({masked})")
                else:
                    print_check(False, f"{var} não configurado")
                    all_present = False

            return all_present

        except ImportError:
            print_check(False, "python-dotenv não instalado")
            return False

    else:
        print_check(False, "Arquivo .env não encontrado")
        print("   Execute: copy .env.example .env")
        print("   Depois edite .env com suas credenciais")
        return False


def check_directories():
    """Verifica e cria diretórios necessários"""
    print_header("Verificando diretórios")

    directories = ['logs', 'storage']
    all_ok = True

    for directory in directories:
        if os.path.exists(directory):
            print_check(True, f"Diretório '{directory}/' existe")
        else:
            try:
                os.makedirs(directory, exist_ok=True)
                print_check(True, f"Diretório '{directory}/' criado")
            except Exception as e:
                print_check(False, f"Erro ao criar '{directory}/': {e}")
                all_ok = False

    return all_ok


def check_dependencies():
    """Verifica se dependências estão instaladas"""
    print_header("Verificando dependências")

    dependencies = [
        ('telegram', 'python-telegram-bot'),
        ('dotenv', 'python-dotenv'),
        ('pydantic', 'pydantic'),
        ('aiohttp', 'aiohttp'),
    ]

    all_installed = True

    for module_name, package_name in dependencies:
        try:
            __import__(module_name)
            print_check(True, f"{package_name} instalado")
        except ImportError:
            print_check(False, f"{package_name} não instalado")
            all_installed = False

    # Verifica claude-agent-sdk separadamente (pode não existir ainda)
    try:
        __import__('claude_agent_sdk')
        print_check(True, "claude-agent-sdk instalado")
    except ImportError:
        print_check(False, "claude-agent-sdk nao instalado (rodara em modo mock)")
        print("   AVISO: Instale para funcionalidade completa")
        # Não falha nesta verificação pois há fallback

    if not all_installed:
        print("\n   Execute: pip install -r requirements.txt")

    return all_installed


def check_config_module():
    """Verifica se módulo de config carrega corretamente"""
    print_header("Verificando configuração")

    try:
        from config.settings import settings
        print_check(True, "Módulo de configuração carregado")

        # Verifica algumas configurações
        print(f"   Modelo Claude: {settings.claude_model}")
        print(f"   Ferramentas: {', '.join(settings.allowed_tools)}")
        print(f"   Rate limit: {settings.max_requests_per_minute}/min")
        print(f"   Log level: {settings.log_level}")

        return True

    except Exception as e:
        print_check(False, f"Erro ao carregar configuração: {e}")
        return False


def print_next_steps():
    """Imprime próximos passos"""
    print_header("Proximos Passos")

    print("1.  Criar seu bot no Telegram:")
    print("   - Abra o Telegram e busque @BotFather")
    print("   - Envie /newbot e siga as instrucoes")
    print("   - Copie o token fornecido\n")

    print("2.  Obter seu User ID:")
    print("   - Busque @userinfobot no Telegram")
    print("   - Envie /start")
    print("   - Copie o ID fornecido\n")

    print("3.  Configurar arquivo .env:")
    print("   - Edite o arquivo .env")
    print("   - Cole o token do bot em TELEGRAM_BOT_TOKEN")
    print("   - Cole seu user ID em ALLOWED_USER_IDS")
    print("   - Cole sua API key Anthropic em ANTHROPIC_API_KEY\n")

    print("4.  Instalar dependencias:")
    print("   - Execute: pip install -r requirements.txt\n")

    print("5.  Iniciar o bot:")
    print("   - Execute: python main.py\n")


def main():
    """Função principal"""
    print_header("Setup do Bot Telegram + Claude Agent SDK")

    checks = [
        ("Python", check_python_version()),
        ("Arquivo .env", check_env_file()),
        ("Diretórios", check_directories()),
        ("Dependências", check_dependencies()),
        ("Configuração", check_config_module()),
    ]

    # Resumo
    print_header("Resumo da Verificação")

    passed = sum(1 for _, result in checks if result)
    total = len(checks)

    for name, result in checks:
        print_check(result, name)

    print(f"\n{passed}/{total} verificacoes passaram")

    # Resultado final
    if all(result for _, result in checks):
        print_header("Setup Completo!")
        print("Tudo pronto! Execute: python main.py\n")
        return 0
    else:
        print_header("Setup Incompleto")
        print("Corrija os erros acima antes de executar o bot.\n")
        print_next_steps()
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)

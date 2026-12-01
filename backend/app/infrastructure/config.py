"""Configuração de infraestrutura (env + defaults)."""
import os

# Ambiente: "development" (padrão) | "production". Em produção, segredos/senha-mestra
# NÃO têm fallback inseguro — precisam vir de variáveis de ambiente.
APP_ENV = os.getenv("APP_ENV", "development")
IS_PROD = APP_ENV.strip().lower() in ("production", "prod")

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./che.db")
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploads")

# Bucket S3-compatível (Railway Storage / R2 / MinIO / AWS). Se vazio → disco local.
S3_ENDPOINT_URL = os.getenv("S3_ENDPOINT_URL", "").strip()
S3_BUCKET = os.getenv("S3_BUCKET", "").strip()
S3_ACCESS_KEY_ID = os.getenv("S3_ACCESS_KEY_ID", "").strip()
S3_SECRET_ACCESS_KEY = os.getenv("S3_SECRET_ACCESS_KEY", "").strip()
S3_REGION = os.getenv("S3_REGION", "auto").strip()

# Senha-mestra do admin — bootstrap/recuperação, apenas via env.
# Backdoor "1989" NÃO existe mais em produção: só é oferecido como conveniência de
# desenvolvimento quando a env não está definida e APP_ENV != production.
_master = os.getenv("MASTER_ADMIN_PASSWORD")
if not _master and not IS_PROD:
    _master = "1989"  # somente desenvolvimento local
MASTER_ADMIN_PASSWORD = _master  # None em produção se a env não for definida

# Semana de virada de mês: data ISO (AAAA-MM-DD) a partir da qual a referência
# segue a escala real da semana inteira (sem débito/crédito fantasma). Dias antes
# da data mantêm a jornada fixa legada (8h/4h), então fechamentos passados não
# mudam. Vazio = desligada. Rollback = esvaziar a variável; nada é gravado.
BOUNDARY_WEEK_FROM = os.getenv("BOUNDARY_WEEK_FROM", "").strip()
if BOUNDARY_WEEK_FROM:
    from datetime import date as _date
    _date.fromisoformat(BOUNDARY_WEEK_FROM)  # falha cedo se o formato estiver errado

def _int_env(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)).strip())
    except ValueError:
        return default


# Vários workers (processos) mantêm cópia do estado do motor em memória. A cada
# ENGINE_REFRESH_SECONDS um worker confere (1 SELECT) se a versão no banco mudou e, se sim,
# recarrega; a cada ENGINE_FULL_RELOAD_SECONDS recarrega mesmo sem mudança de versão
# (cobre SQL manual / rollback de regra). 0 desliga a checagem periódica (testes).
ENGINE_REFRESH_SECONDS = _int_env("ENGINE_REFRESH_SECONDS", 5)
ENGINE_FULL_RELOAD_SECONDS = _int_env("ENGINE_FULL_RELOAD_SECONDS", 300)

# Pool de conexões (só Postgres). Padrões do SQLAlchemy; ajustáveis por env.
DB_POOL_SIZE = _int_env("DB_POOL_SIZE", 5)
DB_MAX_OVERFLOW = _int_env("DB_MAX_OVERFLOW", 10)
# Conexão ociosa há mais que isso é testada (SELECT 1) antes do uso; abaixo disso, não
# gasta uma ida e volta ao banco remoto por requisição (antes: pool_pre_ping em todo checkout).
DB_PING_IDLE_SECONDS = _int_env("DB_PING_IDLE_SECONDS", 15)
# Tempo máximo para abrir uma conexão (o Neon pode levar alguns segundos para acordar).
DB_CONNECT_TIMEOUT = _int_env("DB_CONNECT_TIMEOUT", 20)

CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]

_invalid_origins = [o for o in CORS_ORIGINS if o == "*" or not (o.startswith("http://") or o.startswith("https://"))]
if _invalid_origins:
    msg = (
        f"CORS_ORIGINS inválido: {_invalid_origins}. Cada origem deve ser uma URL "
        "completa (http:// ou https://); curinga (\"*\") não é permitido."
    )
    if IS_PROD:
        raise RuntimeError(msg)
    print(f"[config] AVISO: {msg}")

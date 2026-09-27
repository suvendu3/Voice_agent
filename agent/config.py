"""Central configuration. All secrets come from environment variables (or Key Vault via CSI mount -> env)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


def _b(name: str, default: str = "false") -> bool:
    return os.getenv(name, default).strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    company_name: str = os.getenv("COMPANY_NAME", "Nova Telecom")
    agent_name: str = os.getenv("AGENT_NAME", "Asha")
    agent_dispatch_name: str = os.getenv("AGENT_DISPATCH_NAME", "telecom-support")
    default_language: str = os.getenv("DEFAULT_LANGUAGE", "en")

    # LLM
    llm_provider: str = os.getenv("LLM_PROVIDER", "azure")  # azure | openai
    azure_openai_endpoint: str = os.getenv("AZURE_OPENAI_ENDPOINT", "")
    azure_openai_deployment: str = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o")
    azure_openai_fallback_deployment: str = os.getenv("AZURE_OPENAI_FALLBACK_DEPLOYMENT", "gpt-4o-mini")
    azure_openai_api_version: str = os.getenv("OPENAI_API_VERSION", "2024-10-21")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o")
    openai_fallback_model: str = os.getenv("OPENAI_FALLBACK_MODEL", "gpt-4o-mini")
    llm_timeout_s: float = float(os.getenv("LLM_TIMEOUT_S", "8"))

    # STT / TTS
    deepgram_model: str = os.getenv("DEEPGRAM_MODEL", "nova-3")
    elevenlabs_voice_id: str = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")
    elevenlabs_model: str = os.getenv("ELEVENLABS_MODEL", "eleven_flash_v2_5")
    azure_tts_voice: str = os.getenv("AZURE_TTS_VOICE", "en-IN-NeerjaNeural")

    # Backends
    backend_mode: str = os.getenv("BACKEND_MODE", "http")  # http | inprocess
    mock_crm_url: str = os.getenv("MOCK_CRM_URL", "http://localhost:8001")
    mock_crm_api_key: str = os.getenv("MOCK_CRM_API_KEY", "dev-key")
    tool_timeout_s: float = float(os.getenv("TOOL_TIMEOUT_S", "3"))

    # Memory / RAG
    redis_url: str = os.getenv("REDIS_URL", "")
    postgres_dsn: str = os.getenv("POSTGRES_DSN", "")
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
    rag_top_k: int = int(os.getenv("RAG_TOP_K", "3"))
    rag_backend: str = os.getenv("RAG_BACKEND", "chroma").lower()
    chroma_path: str = os.getenv("CHROMA_PATH", "./data/chroma")
    chroma_collection: str = os.getenv("CHROMA_COLLECTION", "telecom_kb")
    chroma_host: str = os.getenv("CHROMA_HOST", "")
    chroma_port: int = int(os.getenv("CHROMA_PORT", "8000"))
    memory_retention_days: int = int(os.getenv("MEMORY_RETENTION_DAYS", "90"))

    # Guardrails
    max_failed_verifications: int = int(os.getenv("MAX_FAILED_VERIFICATIONS", "3"))
    frustration_threshold: int = int(os.getenv("FRUSTRATION_THRESHOLD", "2"))

    # Observability
    otel_endpoint: str = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "")
    metrics_port: int = int(os.getenv("METRICS_PORT", "9464"))
    transcripts_dir: str = os.getenv("TRANSCRIPTS_DIR", "./data/transcripts")
    enable_recording: bool = _b("ENABLE_RECORDING", "false")

    human_transfer_number: str = os.getenv("HUMAN_TRANSFER_NUMBER", "tel:+918000000000")
    extra: dict = field(default_factory=dict)


SETTINGS = Settings()

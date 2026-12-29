"""Application configuration and honest deployment boundaries."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "AgriVerity")
    app_version: str = "2.0.0"
    environment: str = os.getenv("ENVIRONMENT", "development")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./data/agriverity.db")
    uploads_dir: str = os.getenv("UPLOADS_DIR", "./data/uploads")

    # Security & auth
    auth_enabled: bool = os.getenv("AUTH_ENABLED", "false").lower() == "true"
    jwt_secret: str = os.getenv("JWT_SECRET", "agriverity-dev-jwt-secret-change-in-production")
    jwt_exp_minutes: int = int(os.getenv("JWT_EXP_MINUTES", "720"))
    allowed_origins: list[str] = field(
        default_factory=lambda: [
            o.strip()
            for o in os.getenv(
                "ALLOWED_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000"
            ).split(",")
            if o.strip()
        ]
    )
    rate_limit_per_minute: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "600"))

    # Stellar / Soroban configuration
    stellar_enabled: bool = os.getenv("STELLAR_ENABLED", "false").lower() == "true"
    stellar_network: str = os.getenv("STELLAR_NETWORK", "testnet")
    stellar_rpc_url: str = os.getenv(
        "STELLAR_RPC_URL", "https://soroban-testnet.stellar.org"
    )
    stellar_horizon_url: str = os.getenv(
        "STELLAR_HORIZON_URL", "https://horizon-testnet.stellar.org"
    )
    stellar_network_passphrase: str = os.getenv(
        "STELLAR_NETWORK_PASSPHRASE", "Test SDF Network ; September 2015"
    )
    stellar_project_registry_id: str = os.getenv("STELLAR_PROJECT_REGISTRY_ID", "")
    stellar_evidence_verification_id: str = os.getenv("STELLAR_EVIDENCE_VERIFICATION_ID", "")
    stellar_funding_escrow_id: str = os.getenv("STELLAR_FUNDING_ESCROW_ID", "")
    stellar_native_sac_id: str = os.getenv(
        "STELLAR_NATIVE_SAC_ID",
        "CDLZFC3SYJYDZT7K67VZ75HPJVIEUVNIXF47ZG2FB2RMQQVU2HHGCYSC",
    )
    stellar_signer_mode: str = os.getenv("STELLAR_SIGNER_MODE", "external")
    stellar_cli_identity: str = os.getenv("STELLAR_CLI_IDENTITY", "")

    @property
    def db_path(self) -> Path:
        url = os.getenv("DATABASE_URL", self.database_url)
        raw = url.replace("sqlite:///", "", 1) if url.startswith("sqlite:///") else "./data/agriverity.db"
        p = Path(raw)
        return p if p.is_absolute() else (PROJECT_ROOT / p).resolve()

    @property
    def upload_path(self) -> Path:
        p = Path(os.getenv("UPLOADS_DIR", self.uploads_dir))
        if not p.is_absolute():
            p = (PROJECT_ROOT / p).resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p


def get_settings() -> Settings:
    return Settings(
        app_name=os.getenv("APP_NAME", "AgriVerity"),
        environment=os.getenv("ENVIRONMENT", "development"),
        database_url=os.getenv("DATABASE_URL", "sqlite:///./data/agriverity.db"),
        uploads_dir=os.getenv("UPLOADS_DIR", "./data/uploads"),
        auth_enabled=os.getenv("AUTH_ENABLED", "false").lower() == "true",
        jwt_secret=os.getenv("JWT_SECRET", "agriverity-dev-jwt-secret-change-in-production"),
        jwt_exp_minutes=int(os.getenv("JWT_EXP_MINUTES", "720")),
        stellar_enabled=os.getenv("STELLAR_ENABLED", "false").lower() == "true",
        stellar_network=os.getenv("STELLAR_NETWORK", "testnet"),
        stellar_rpc_url=os.getenv("STELLAR_RPC_URL", "https://soroban-testnet.stellar.org"),
        stellar_horizon_url=os.getenv("STELLAR_HORIZON_URL", "https://horizon-testnet.stellar.org"),
        stellar_network_passphrase=os.getenv(
            "STELLAR_NETWORK_PASSPHRASE", "Test SDF Network ; September 2015"
        ),
        stellar_project_registry_id=os.getenv("STELLAR_PROJECT_REGISTRY_ID", ""),
        stellar_evidence_verification_id=os.getenv("STELLAR_EVIDENCE_VERIFICATION_ID", ""),
        stellar_funding_escrow_id=os.getenv("STELLAR_FUNDING_ESCROW_ID", ""),
        stellar_native_sac_id=os.getenv(
            "STELLAR_NATIVE_SAC_ID",
            "CDLZFC3SYJYDZT7K67VZ75HPJVIEUVNIXF47ZG2FB2RMQQVU2HHGCYSC",
        ),
        stellar_signer_mode=os.getenv("STELLAR_SIGNER_MODE", "external"),
        stellar_cli_identity=os.getenv("STELLAR_CLI_IDENTITY", ""),
    )

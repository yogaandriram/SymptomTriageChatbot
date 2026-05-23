from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_env: str = "development"
    app_secret_key: str = "secret"
    app_port: int = 8000
    allowed_origins: str = "http://localhost:3000"

    groq_api_key: str = ""
    groq_model_analysis: str = "llama-3.3-70b-versatile"
    groq_model_extraction: str = "llama-3.3-70b-versatile"

    huggingface_token: str = ""
    embedding_model: str = "medicalai/ClinicalBERT"

    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_username: str = "neo4j"
    neo4j_password: str = ""

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "symptomtriage"
    postgres_user: str = "postgres"
    postgres_password: str = ""
    database_url: str = ""

    max_clarification_turns: int = 3
    min_symptoms_required: int = 2
    urgency_severity_threshold: int = 8

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()

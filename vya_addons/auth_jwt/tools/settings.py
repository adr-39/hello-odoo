from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class AuthJwtSettings(BaseSettings):
    jwt_secret: str = Field(..., min_length=32)
    jwt_algorithm: str = Field("HS256")
    jwt_access_ttl: int = Field(900)
    jwt_refresh_ttl: int = Field(86400)

    model_config = SettingsConfigDict(env_prefix='VYA_', case_sensitive=False)


auth_jwt_settings = AuthJwtSettings()

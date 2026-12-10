from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

from app.core.endpoint_policy import validate_endpoint


class ConfigCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=80)
    base_url: str = Field(max_length=500)
    model_name: str = Field(min_length=1, max_length=120)
    api_key: SecretStr
    output_method: Literal["json_schema", "function_calling"] = "json_schema"
    timeout_seconds: int = Field(default=20, ge=5, le=30)

    @field_validator("api_key")
    @classmethod
    def key_valid(cls, value):
        if not value.get_secret_value().strip() or len(value.get_secret_value()) > 4096:
            raise ValueError("The API key is required and must not exceed 4096 characters")
        return value

    @field_validator("base_url")
    @classmethod
    def endpoint_valid(cls, value):
        return validate_endpoint(value)


class ConfigUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    revision: int = Field(ge=1)
    name: str = Field(min_length=1, max_length=80)
    base_url: str = Field(max_length=500)
    model_name: str = Field(min_length=1, max_length=120)
    api_key: SecretStr | None = None
    output_method: Literal["json_schema", "function_calling"]
    timeout_seconds: int = Field(ge=5, le=30)
    _endpoint = field_validator("base_url")(validate_endpoint)


class RevisionRequest(BaseModel):
    revision: int = Field(ge=1)


class ConfigPublic(BaseModel):
    id: str
    name: str
    protocol: str
    base_url: str
    model_name: str
    output_method: str
    timeout_seconds: int
    revision: int
    tested_revision: int | None
    test_status: str
    tested_at: str | None
    is_active: bool
    has_api_key: bool

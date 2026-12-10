from pydantic import BaseModel, ConfigDict, Field, model_validator


class Rule(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: str = Field(min_length=1, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")
    text: str = Field(min_length=1, max_length=1000)


class CharacterProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: str = Field(default="oliver", min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    version: int = Field(default=1, ge=1)
    name: str = Field(min_length=1, max_length=80)
    facts: list[Rule] = Field(min_length=1, max_length=20)
    voice_rules: list[Rule] = Field(min_length=1, max_length=20)
    boundaries: list[Rule] = Field(min_length=1, max_length=20)
    allowed_creativity: str = Field(min_length=1, max_length=1000)
    max_sentences: int = Field(default=2, ge=1, le=10)
    max_emojis: int = Field(default=1, ge=0, le=10)

    @model_validator(mode="after")
    def validate_rules(self):
        ids = [rule.id for rule in self.facts + self.voice_rules + self.boundaries]
        if len(ids) != len(set(ids)):
            raise ValueError("Character rule IDs must be unique")
        if any(rule_id.startswith("SYS_") for rule_id in ids):
            raise ValueError("The SYS_ prefix is reserved for system rules")
        if len(self.model_dump_json()) > 8000:
            raise ValueError("The character profile must not exceed 8000 characters")
        return self

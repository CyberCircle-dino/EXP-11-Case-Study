from pathlib import Path

from app.schemas.character import CharacterProfile


def get_demo_profile() -> CharacterProfile:
    path = Path(__file__).resolve().parents[1] / "data" / "oliver.json"
    return CharacterProfile.model_validate_json(path.read_text(encoding="utf-8"))

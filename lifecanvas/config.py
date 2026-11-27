from dataclasses import dataclass
import os
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

@dataclass(frozen=True)
class Settings:
    live: bool = False
    db: str = "lifecanvas.sqlite3"
    model: str = "gpt-4o-mini"
    @classmethod
    def from_env(cls):
        return cls(os.getenv("LIFECANVAS_MODE", "demo") == "live", os.getenv("LIFECANVAS_DB", "lifecanvas.sqlite3"), os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini"))

def secret(name):
    value = os.getenv(name, "").strip()
    if not value:
        raise ValueError(f"Missing configuration: {name}")
    return value

"""Ein einfacher Pydantic-AI-Agent mit Konfiguration aus .env."""

import os
import sys
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, ValidationError
from pydantic_ai import Agent, WebSearchTool
from pydantic_ai.capabilities import NativeTool
from pydantic_settings import BaseSettings, SettingsConfigDict

# Den gemeinsamen übergeordneten Ordner für Imports verfügbar machen.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.markdown_tools import read_markdown, write_markdown

PROMPT = (
    "Lies mit read_markdown die Datei "
    "'skills/source_keywords.md'. Finde 20 passende Quellen für Cybergothicnews. "
    "Als Hilfe kannst du diejenigen Stichwörter in 'sources_agent/skills/source_keywords.md' "
    "verwenden, die mit einem '-' gekennzeichnet sind. Solche mit einem '*' am Anfang schließt du "
    "aus.  Schreibe das Ergebnis in die Datei 'results/sources.md"
)

# PROMPT = (
#     "Gib auf der Konsole aus, in welchem Verzeichnis du arbeitest. Lies dann mit read_markdown die Datei "
#     "'skills/source_keywords.md' (gib zunächst den vollständigen Pfad aus) und gib das Ergenis auf der Konsole aus."
# )

SYSTEM_PROMPT = (
    Path(__file__).resolve().parent

    / "skills"
    / "systemprompt.md"
).read_text(encoding="utf-8")

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent.parent / ".env",
        env_file_encoding="utf-8",
        hide_input_in_errors=True,
        # Andere Einträge in der .env (z. B. GMAIL_*) nicht als Fehler werten.
        extra="ignore",
    )

    # "google" = Gemini API (Google AI Studio). "google-gla" ist der alte Name
    # und wird automatisch auf "google" umgestellt.
    provider: Literal["openai", "anthropic", "google", "google-gla"]
    model: str = Field(min_length=1)
    api_key: SecretStr = Field(min_length=1)
    # Websuche des Modells einschalten (bei Google: "Grounding mit Google Suche").
    web_search: bool = False



def main() -> None:
    settings = Settings()
    key = settings.api_key.get_secret_value().strip()
    if not key or key == "HIER_API_KEY_EINTRAGEN":
        raise ValueError("Bitte API_KEY in der .env-Datei eintragen.")

    provider = "google" if settings.provider == "google-gla" else settings.provider

    key_variables = {
        "openai": "OPENAI_API_KEY",
        "anthropic": "ANTHROPIC_API_KEY",
        "google": "GOOGLE_API_KEY",
    }
    os.environ[key_variables[provider]] = key

    capabilities = [NativeTool(WebSearchTool())] if settings.web_search else []

    agent = Agent(f"{provider}:{settings.model}",
                  system_prompt=SYSTEM_PROMPT,
                  tools=[read_markdown, write_markdown],
                  capabilities=capabilities)
    result = agent.run_sync(PROMPT)
    print(result.output)


if __name__ == "__main__":
    try:
        main()
    except (ValidationError, ValueError) as exc:
        print(f"Konfigurationsfehler: {exc}", file=sys.stderr)
        sys.exit(1)
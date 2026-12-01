"""Mail-Agent: liest neue Mails von cybergothicnews@gmail.com und sammelt News.

Nutzt dieselbe .env wie der Quellen-Agent (agents/.env).
"""

import os
import sys
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, ValidationError
from pydantic_ai import Agent
from pydantic_settings import BaseSettings, SettingsConfigDict

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.gmail_tools import read_email, search_emails
from tools.markdown_tools import write_markdown

SYSTEM_PROMPT = (
    "Du bist der Mail-Agent der Redaktion von Cybergothicnews, einem Magazin "
    "ausschließlich für elektronische Gothicmusik (EBM, Futurepop, Darkelectro, "
    "Hellelectro, Harsh Electro, Industrial) – z. B. SITD, Synthattack, ES23, "
    "VNV Nation, Combichrist. Kein Mittelalter, kein Metal. Labels schicken auch "
    "Mails zu anderen Genres: Diese sortierst du aus. Du liest Mails nur, du "
    "antwortest nie und versendest nichts. Nenne nie Eventim. Gib keine "
    "privaten Kontaktdaten (Mailadressen, Telefonnummern) in deinen Ergebnissen weiter."
)

PROMPT = (
    "Suche mit search_emails die Mails der letzten 7 Tage. Lies mit read_email alle, "
    "die nach Pressemitteilung, Release-, Tour- oder Festivalnews aussehen. "
    "Schreibe das Ergebnis mit write_markdown nach 'results/mail_news.md' "
    "(overwrite=True). Pro News: Band, Art der News (Album, Single, Tour, Festival), "
    "Datum, 2–3 Sätze Inhalt, Links zu Promo- oder Albumbildern, Mail-id. "
    "Am Ende eine kurze Liste der aussortierten Mails mit Grund."
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent.parent / ".env",
        env_file_encoding="utf-8",
        hide_input_in_errors=True,
        # Andere Einträge in der .env (z. B. GMAIL_*) nicht als Fehler werten.
        extra="ignore",
    )

    provider: Literal["openai", "anthropic", "google", "google-gla"]
    model: str = Field(min_length=1)
    api_key: SecretStr = Field(min_length=1)
    web_search: bool = False
    gmail_address: str = Field(min_length=3)
    gmail_app_password: SecretStr = Field(min_length=1)


def main() -> None:
    settings = Settings()
    provider = "google" if settings.provider == "google-gla" else settings.provider
    key_variables = {
        "openai": "OPENAI_API_KEY",
        "anthropic": "ANTHROPIC_API_KEY",
        "google": "GOOGLE_API_KEY",
    }
    os.environ[key_variables[provider]] = settings.api_key.get_secret_value().strip()
    os.environ["GMAIL_ADDRESS"] = settings.gmail_address
    os.environ["GMAIL_APP_PASSWORD"] = settings.gmail_app_password.get_secret_value()

    agent = Agent(
        f"{provider}:{settings.model}",
        system_prompt=SYSTEM_PROMPT,
        tools=[search_emails, read_email, write_markdown],
    )
    result = agent.run_sync(PROMPT)
    print(result.output)


if __name__ == "__main__":
    try:
        main()
    except (ValidationError, ValueError) as exc:
        print(f"Konfigurationsfehler: {exc}", file=sys.stderr)
        sys.exit(1)

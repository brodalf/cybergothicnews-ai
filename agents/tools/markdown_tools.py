"""Datei-Tools für den Agenten."""

from pathlib import Path

from pydantic_ai import ModelRetry


PROJECT_DIR = Path(__file__).resolve().parent
SOURCE_AGENT_SKILLS_DIR = PROJECT_DIR.parent / "sources_agent" / "skills"
SOURCE_AGENT_RESULTS_DIR = PROJECT_DIR.parent / "sources_agent" / "results"


def write_markdown(path: str, content: str, overwrite: bool = False) -> str:
    """Speichert UTF-8-Markdown im tools-Projektordner oder Quellen-Ergebnisordner.

    Nutze dieses Tool, wenn die Aufgabe das Speichern von Markdown verlangt.
    Fehlende Unterordner werden angelegt. Es wird der vollständige Inhalt
    geschrieben, nicht angehängt. Überschreibe bestehende Dateien nur, wenn
    die Aufgabe deren Änderung verlangt.

    Args:
        path: Zielpfad relativ zum Projektordner oder mit results/ als Präfix
            relativ zu sources_agent/results, z. B. results/sources.md.
        content: Vollständiger Markdown-Text, der gespeichert werden soll.
        overwrite: True ersetzt eine vorhandene Datei vollständig.
            False schützt vorhandene Dateien vor dem Überschreiben.
    """
    try:
        requested_path = Path(path)
        if requested_path.is_absolute():
            file_path = requested_path.resolve()
        elif requested_path.parts and requested_path.parts[0] == "results":
            file_path = (
                SOURCE_AGENT_RESULTS_DIR
                / requested_path.relative_to("results")
            ).resolve()
        else:
            file_path = (PROJECT_DIR / requested_path).resolve()

        if not (
            file_path.is_relative_to(PROJECT_DIR)
            or file_path.is_relative_to(SOURCE_AGENT_RESULTS_DIR)
        ):
            raise ModelRetry(
                "Die Datei muss im tools-Projektordner oder im results-Verzeichnis "
                "von sources_agent liegen."
            )
        if file_path.suffix.lower() not in {".md", ".markdown"}:
            raise ModelRetry("Bitte eine Markdown-Datei (.md oder .markdown) angeben.")
        # Vor dem Öffnen prüfen, damit Kodierungsfehler keine Datei leeren.
        content.encode("utf-8")
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with file_path.open("w" if overwrite else "x", encoding="utf-8") as file:
            file.write(content)
        return f"Markdown-Datei gespeichert: {file_path}"
    except FileExistsError as exc:
        raise ModelRetry(
            "Die Datei existiert bereits. Wähle einen anderen Pfad oder nutze "
            "overwrite=True, wenn die Aufgabe das Ersetzen der Datei verlangt."
        ) from exc
    except (OSError, UnicodeError, ValueError) as exc:
        raise ModelRetry(
            "Die Markdown-Datei konnte nicht geschrieben werden. Prüfe den Pfad, "
            "die Schreibrechte und den Text."
        ) from exc


def read_markdown(path: str) -> str:
    """Liest eine UTF-8-Markdown-Datei und liefert ihren vollständigen Text.

    Nutze dieses Tool, wenn du für die Aufgabe den Inhalt einer Markdown-Datei
    benötigst. Erlaubt sind .md und .markdown innerhalb des Projektordners oder
    des skills-Verzeichnisses von sources_agent.

    Args:
        path: Dateipfad relativ zum Projektordner, z. B. README.md, oder relativ
            zu sources_agent/skills, z. B. skills/source_keywords.md.
    """
    try:
        requested_path = Path(path)
        if requested_path.is_absolute():
            file_path = requested_path.resolve()
        elif requested_path.parts and requested_path.parts[0] == "skills":
            file_path = (SOURCE_AGENT_SKILLS_DIR / requested_path.relative_to("skills")).resolve()
        else:
            file_path = (PROJECT_DIR / requested_path).resolve()

        if not (
            file_path.is_relative_to(PROJECT_DIR)
            or file_path.is_relative_to(SOURCE_AGENT_SKILLS_DIR)
        ):
            raise ModelRetry(
                "Die Datei muss im tools-Projektordner oder im skills-Verzeichnis "
                "von sources_agent liegen."
            )
        if file_path.suffix.lower() not in {".md", ".markdown"}:
            raise ModelRetry("Bitte eine Markdown-Datei (.md oder .markdown) angeben.")
        return file_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError, ValueError) as exc:
        raise ModelRetry(
            "Die Markdown-Datei konnte nicht gelesen werden. Prüfe den Pfad, "
            "die Leserechte und die UTF-8-Kodierung."
        ) from exc
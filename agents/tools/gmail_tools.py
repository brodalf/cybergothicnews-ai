"""Gmail-Tools für den Agenten (nur lesen, per IMAP).

Zugang über die Umgebungsvariablen GMAIL_ADDRESS und GMAIL_APP_PASSWORD
(ein Google-App-Passwort, nicht das normale Passwort).
Das Postfach wird nur gelesen: Mails werden nicht verändert,
nicht als gelesen markiert, nicht gelöscht und nicht versendet.
"""

import email
import imaplib
import os
from email.header import decode_header, make_header
from email.message import Message
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser

from pydantic_ai import ModelRetry

IMAP_HOST = "imap.gmail.com"
MAX_BODY_CHARS = 8000


def _all_mail_folder(imap: imaplib.IMAP4_SSL) -> str:
    """Findet den Ordner "Alle Nachrichten" (Name hängt von der Kontosprache ab)."""
    status, folders = imap.list()
    if status == "OK":
        for line in folders or []:
            text = line.decode("utf-8", errors="replace") if isinstance(line, bytes) else str(line)
            if "\\All" in text:
                return text[text.rfind(' "/" ') + 5:].strip()
    return "INBOX"


def _connect() -> imaplib.IMAP4_SSL:
    address = os.environ.get("GMAIL_ADDRESS", "").strip()
    password = os.environ.get("GMAIL_APP_PASSWORD", "").replace(" ", "").strip()
    if not address or not password:
        raise ModelRetry("GMAIL_ADDRESS oder GMAIL_APP_PASSWORD fehlt in der .env-Datei.")
    imap = imaplib.IMAP4_SSL(IMAP_HOST)
    try:
        imap.login(address, password)
        # readonly=True: Postfach nur ansehen, nichts verändern.
        status, _ = imap.select(_all_mail_folder(imap), readonly=True)
        if status != "OK":
            status, _ = imap.select("INBOX", readonly=True)
        if status != "OK":
            raise ModelRetry("Postfach konnte nicht geöffnet werden.")
    except imaplib.IMAP4.error as exc:
        imap.logout()
        raise ModelRetry(
            "Anmeldung bei Gmail fehlgeschlagen. Adresse und App-Passwort prüfen."
        ) from exc
    return imap


def _decode(value: str | None) -> str:
    if not value:
        return ""
    try:
        return str(make_header(decode_header(value)))
    except Exception:
        return value


class _TextFromHtml(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.links: list[str] = []
        self._skip = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip = True
        if tag == "a":
            href = dict(attrs).get("href") or ""
            if href.startswith("http"):
                self.links.append(href)
        if tag in ("br", "p", "div", "tr", "li"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip = False

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def _body_and_attachments(msg: Message) -> tuple[str, list[str], list[str]]:
    plain, html, attachments = "", "", []
    for part in msg.walk():
        if part.is_multipart():
            continue
        filename = part.get_filename()
        if filename:
            attachments.append(f"{_decode(filename)} ({part.get_content_type()})")
            continue
        payload = part.get_payload(decode=True) or b""
        text = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
        if part.get_content_type() == "text/plain" and not plain:
            plain = text
        elif part.get_content_type() == "text/html" and not html:
            html = text
    links: list[str] = []
    if html:
        parser = _TextFromHtml()
        parser.feed(html)
        links = list(dict.fromkeys(parser.links))[:30]
        if not plain:
            plain = "".join(parser.parts)
    lines = [line.strip() for line in plain.splitlines()]
    body = "\n".join(line for line in lines if line)
    return body, attachments, links


def search_emails(query: str = "", days: int = 7, max_results: int = 20) -> str:
    """Sucht Mails im Postfach von Cybergothicnews und listet sie auf (nur lesen).

    Nutze dieses Tool, um Pressemitteilungen von Labels, Bands und Festivals
    zu finden. Danach mit read_email einzelne Mails vollständig lesen.

    Args:
        query: Gmail-Suchbegriffe wie in der Gmail-Suchleiste, z. B.
            'from:label.de', 'subject:album', 'has:attachment'. Leer = alle Mails.
        days: Nur Mails der letzten X Tage (1 bis 60).
        max_results: Höchstzahl der Treffer (1 bis 50), neueste zuerst.
    """
    days = max(1, min(int(days), 60))
    max_results = max(1, min(int(max_results), 50))
    gmail_query = f"newer_than:{days}d {query}".strip().replace('"', "'")
    imap = _connect()
    try:
        status, data = imap.uid("SEARCH", "X-GM-RAW", f'"{gmail_query}"')
        if status != "OK":
            raise ModelRetry("Die Suche ist fehlgeschlagen. Suchbegriffe vereinfachen.")
        uids = (data[0] or b"").split()[-max_results:][::-1]
        if not uids:
            return f"Keine Mails gefunden für: {gmail_query}"
        rows = []
        for uid in uids:
            status, parts = imap.uid(
                "FETCH", uid, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])"
            )
            if status != "OK" or not parts or not isinstance(parts[0], tuple):
                continue
            header = email.message_from_bytes(parts[0][1])
            try:
                date = parsedate_to_datetime(header["Date"]).strftime("%Y-%m-%d")
            except Exception:
                date = "?"
            rows.append(
                f"- id {uid.decode()} | {date} | {_decode(header['From'])} | "
                f"{_decode(header['Subject'])}"
            )
        return f"{len(rows)} Mails für '{gmail_query}':\n" + "\n".join(rows)
    finally:
        imap.logout()


def read_email(email_id: str) -> str:
    """Liest eine Mail vollständig als Text (nur lesen, markiert nichts als gelesen).

    Liefert Absender, Betreff, Datum, Text, Links (z. B. zu Promo-Fotos
    oder Download-Bereichen) und die Namen der Anhänge.

    Args:
        email_id: Die id aus dem Ergebnis von search_emails, z. B. '4711'.
    """
    if not str(email_id).strip().isdigit():
        raise ModelRetry("email_id muss die Zahl aus search_emails sein.")
    imap = _connect()
    try:
        status, parts = imap.uid("FETCH", str(email_id).strip(), "(BODY.PEEK[])")
        if status != "OK" or not parts or not isinstance(parts[0], tuple):
            raise ModelRetry("Mail nicht gefunden. id aus search_emails verwenden.")
        msg = email.message_from_bytes(parts[0][1])
    finally:
        imap.logout()
    body, attachments, links = _body_and_attachments(msg)
    if len(body) > MAX_BODY_CHARS:
        body = body[:MAX_BODY_CHARS] + "\n[… gekürzt]"
    out = [
        f"Von: {_decode(msg['From'])}",
        f"Betreff: {_decode(msg['Subject'])}",
        f"Datum: {msg['Date']}",
        "",
        body or "(kein Text)",
    ]
    if links:
        out += ["", "Links:"] + [f"- {link}" for link in links]
    if attachments:
        out += ["", "Anhänge:"] + [f"- {a}" for a in attachments]
    return "\n".join(out)

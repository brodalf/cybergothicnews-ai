# Gmail (cybergothicnews@gmail.com) in den Agenten einbinden

Repo: `brodalf/cybergothicnews-ai` · Stand: 01.12.2026

## Was es tut

Ein neuer **Mail-Agent** liest die Mails der letzten 7 Tage, sortiert
Nicht-Elektronisches aus und schreibt die News nach
`agents/sources_agent/results/mail_news.md`.

- **Nur lesen:** Das Postfach wird schreibgeschützt geöffnet. Es werden keine
  Mails verschickt, gelöscht oder als gelesen markiert.
- Pro News: Band, Art (Album, Tour, Festival …), Datum, kurzer Inhalt,
  Links zu Promo-Bildern, Mail-ID.

## Warum IMAP und nicht die Gmail-API?

Die Gmail-API braucht ein Google-Cloud-Projekt mit OAuth. Bei einer privaten
@gmail.com-Adresse läuft die Anmeldung im Modus „Testing“ nach **7 Tagen** ab –
für einen automatischen Agenten unpraktisch. IMAP mit App-Passwort läuft dauerhaft
und braucht keine zusätzlichen Pakete.

## Schritt 1 – App-Passwort erstellen

1. Mit cybergothicnews@gmail.com bei Google anmelden.
2. **Bestätigung in zwei Schritten** einschalten (falls noch nicht aktiv).
3. https://myaccount.google.com/apppasswords öffnen.
4. Name eingeben, z. B. „Mail-Agent“ → **Erstellen**.
5. Den 16-stelligen Code kopieren (Leerzeichen sind egal).

Wichtig: Das App-Passwort gibt vollen Zugriff auf das Postfach. Nur in der `.env`
speichern. Bei Verdacht sofort auf derselben Seite löschen.

## Schritt 2 – Pakete installieren

```bash
pip install -r requirements.txt
```

Die Dateien liegen bereits im Repo: `agents/tools/gmail_tools.py`,
`agents/sources_agent/agent_mailnews.py` und der angepasste
`agents/sources_agent/agent_sourcefinder.py`.

## Schritt 3 – `.env` ergänzen

`agents/.env.example` nach `agents/.env` kopieren und ausfüllen (die `.env` ist durch `.gitignore` geschützt):

```env
PROVIDER=google
MODEL=gemini-3.8-flash
API_KEY=dein-gemini-schlüssel
WEB_SEARCH=false
GMAIL_ADDRESS=cybergothicnews@gmail.com
GMAIL_APP_PASSWORD=abcd efgh ijkl mnop
```

## Schritt 4 – Starten

```bash
python agents/sources_agent/agent_mailnews.py
```

## Getestet

Mit einem simulierten Postfach (ohne echte Zugangsdaten):

- Suche, Lesen, Umlaute im Betreff, Links und Anhänge funktionieren.
- Postfach wird nur schreibgeschützt geöffnet; Mails werden nicht als gelesen markiert.
- Der Ordner „Alle Nachrichten“ wird auch bei deutscher Kontosprache gefunden.
- Beide Agenten starten mit der gemeinsamen `.env`.

Ein Test mit dem echten Postfach steht noch aus.

## Datenschutz (DSGVO)

- Der Mailinhalt geht an den gewählten KI-Anbieter (z. B. Google Gemini).
- Pressemails enthalten oft Namen und Kontaktdaten von PR-Leuten.
  Der Agent ist angewiesen, diese **nicht** in die Ergebnisse zu übernehmen.
- Die Weitergabe an den KI-Anbieter selbst lässt sich damit aber nicht vermeiden.
  Wer das ausschließen will, braucht ein selbst gehostetes Modell.

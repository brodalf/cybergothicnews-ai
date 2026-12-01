# Google Gemini API in den Quellen-Agenten einbinden

Repo: `brodalf/cybergothicnews-ai` – Datei `agents/sources_agent/agent_sourcefinder.py`
Stand: 01.12.2026

## Ausgangslage

- Der Agent nutzt **Pydantic AI**. Google ist dort schon vorgesehen (`google-gla`).
- **Problem:** In der aktuellen Pydantic-AI-Version (2.77) gibt es `google-gla` nicht mehr.
  Der neue Name ist `google`. Mit `google-gla` bricht der Agent mit „Unknown model“ ab.
- **Zweites Problem:** Der Agent hat bisher **keinen Internetzugang**. Die „20 Quellen“
  kommen nur aus dem Wissen des Modells und können veraltet oder erfunden sein.
  Die angepasste Version kann die Google-Suche des Modells nutzen.

## Schritt 1 – API-Schlüssel holen

1. https://aistudio.google.com öffnen und mit dem Google-Konto anmelden.
2. „Get API key“ → „Create API key“.
3. Schlüssel kopieren. Nirgends öffentlich ablegen.

Für die **Websuche** braucht das Projekt ein Rechnungskonto (Billing) in Google Cloud.
Im kostenlosen Kontingent ist die Google-Suche nicht verfügbar.

## Schritt 2 – Pakete installieren

```bash
pip install -r requirements.txt
```

## Schritt 3 – `.env` anlegen

Ort: `agents/.env` (diesen Pfad liest der Agent; `.gitignore` schützt die Datei bereits).

```env
PROVIDER=google
MODEL=gemini-3.8-flash
API_KEY=dein-schlüssel
WEB_SEARCH=true
```

- Günstiger: `MODEL=gemini-3.5-flash-lite`
- Ohne Rechnungskonto: `WEB_SEARCH=false`

## Schritt 4 – Agent-Datei

Die angepasste `agents/sources_agent/agent_sourcefinder.py` ist bereits im Repo:

- `google` als Anbieter; `google-gla` wird automatisch umgestellt.
- Neue Einstellung `WEB_SEARCH` schaltet die Websuche ein.

## Schritt 5 – Starten

```bash
python agents/sources_agent/agent_sourcefinder.py
```

Ergebnis: `agents/sources_agent/results/sources.md`

## Kosten (Stand 01.12.2026, laut Google-Preisseite)

| Modell | Kostenlos nutzbar | Bezahlt pro 1 Mio. Tokens (Eingabe / Ausgabe) |
|---|---|---|
| gemini-3.8-flash | ja | 0,75 $ / 3,75 $ bis 31.12.2026, danach 1,50 $ / 7,50 $ |
| gemini-3.5-flash-lite | ja | 0,30 $ / 2,50 $ |

Google-Suche: 5.000 Suchen pro Monat frei (nur bezahlter Zugang), danach 14 $ pro 1.000.
Ein Lauf des Quellen-Agenten kostet grob im Cent-Bereich.

## Datenschutz (DSGVO)

- Für Nutzer in der EU gelten laut Google-Bedingungen die strengeren Regeln
  für bezahlte Dienste auch im kostenlosen Kontingent: Eingaben werden nicht
  zum Training genutzt.
- Aber: Google darf Daten kurzzeitig in jedem Land verarbeiten, in dem es
  Rechenzentren hat – also auch in den USA.
- Der Quellen-Agent verarbeitet nur öffentliche Szene-Infos, keine Personendaten.
  Das Risiko ist daher gering. Keine personenbezogenen Daten an den Agenten geben.

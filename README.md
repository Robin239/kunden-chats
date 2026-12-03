# Kunden-Chats

Eine Leiste für die Claude-Desktop-App (Code-Tab, macOS): alle Chats je Kunde, mit eigener Farbe je Kunde, dem Wochentag über jedem Tag und dem Status jedes Chats.

*A side pane for the Claude desktop app that lists your chats per customer (sidebar section), grouped by weekday, with open/done status. UI in German.*

## Was sie zeigt

- Je Kunde (= Abschnitt in der Seitenleiste der App) eine Zeile in seiner Farbe, mit Anzahl der Chats und „n offen“ in Rot.
- Aufgeklappt: die Chats nach Tagen, mit Wochentag als Überschrift, und je Chat ein Statuszeichen: ● wartet auf dich, ◐ zum Prüfen, ✓ erledigt, ○ ohne Status. Bei offenen Chats steht darunter, was fehlt.
- Ein Klick auf einen Chat öffnet ihn.
- Filter „Alle / Offen / Erledigt“, ↻ zum Neuladen und „Als Seite“ für eine große Übersicht im Browser.
- Lädt jede Minute neu. Geplante Aufgaben stehen gesammelt unten, je Aufgabe nur der letzte Lauf.

## Installieren

In einer Claude-Code-Sitzung im Terminal:

```
/plugin install kunden-chats --marketplace Robin239/kunden-chats
```

Mit `y` den Marktplatz hinzufügen, dann den Bereich wählen (Benutzer).

Oder in der Shell:

```bash
claude plugin install kunden-chats --marketplace Robin239/kunden-chats
```

In der Desktop-App, wo `/plugin` nicht läuft: auf + neben dem Eingabefeld klicken, dann Plugins, „Add marketplace“ mit `Robin239/kunden-chats`, dann „Add plugin“.

Die Leiste öffnet sich in jedem neuen Chat rechts neben dem Gespräch. Geschlossen holt `/kunden` sie zurück.

## Voraussetzungen

- macOS mit der Claude-Desktop-App (liest deren Sitzungsdaten unter `~/Library/Application Support/Claude`).
- `/usr/bin/python3` (auf jedem Mac mit den Command Line Tools vorhanden).
- Am meisten bringt sie, wenn die Chats in der Seitenleiste in Abschnitte je Kunde sortiert sind.

## Einstellungen (optional)

`~/.claude/kunden-chats/einstellungen.json`:

```json
{
  "seite": "~/Desktop/Chat-Übersicht.html",
  "regeln": [["Kunde A", "kunde-a|projekt-x"], ["Kunde B", "kundeb"]]
}
```

- `seite`: wohin „Als Seite“ die HTML-Übersicht schreibt (sonst `~/.claude/kunden-chats/Chat-Übersicht.html`).
- `regeln`: ordnen Chats, die in keinem Abschnitt liegen, über ihren Titel einem Kunden zu (regulärer Ausdruck, erste passende Regel gewinnt).

## Datenschutz

Die Mod liest nur lokal und sendet nichts. Sie ändert keine Chats und keine Einstellungen der App. Gespeichert wird nur ein Zwischenspeicher unter `~/.claude/kunden-chats/`, damit das Neuladen schnell bleibt.

## Lizenz

MIT

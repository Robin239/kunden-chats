#!/usr/bin/env python3
"""Chat-Übersicht je Kunde für die Claude-Desktop-App (macOS), nur lesend.

Liest die Sitzungen der App und die Abschnitte der Seitenleiste und gruppiert die Chats danach.
  --json      Daten für die Mod kunden-chats
  (ohne)      schreibt die Übersicht als HTML-Seite
  --oeffnen   schreibt die Seite und öffnet sie
Optionale Einstellungen in ~/.claude/kunden-chats/einstellungen.json:
  {"seite": "~/Pfad/Chat-Übersicht.html", "regeln": [["Kunde A", "regex für den Titel"], ...]}
Regeln ordnen Chats ohne Abschnitt über ihren Titel zu (erste passende gewinnt)."""
import glob, html, json, os, re, subprocess, sys, datetime as dt

APP = os.path.expanduser("~/Library/Application Support/Claude")
DATEN = os.path.expanduser("~/.claude/kunden-chats")
try:
    with open(os.path.join(DATEN, "einstellungen.json"), encoding="utf-8") as _e:
        EINST = json.load(_e)
except (OSError, ValueError):
    EINST = {}
ZIEL = os.path.expanduser(EINST.get("seite") or os.path.join(DATEN, "Chat-Übersicht.html"))
REGELN = [tuple(r) for r in EINST.get("regeln", [])]
TAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September",
          "Oktober", "November", "Dezember"]
FARBEN = ["#d9a441", "#5b8def", "#e0679a", "#3fb8af", "#a77bf3", "#e8875a", "#6cc551", "#4fb3e8",
          "#d46a6a", "#c9c24d", "#8f9cf7", "#5fd1a0", "#f08bd0", "#b8875f", "#7bc8f6", "#e5a3ff"]
STATUS = {  # status_category der App -> (Schlüssel, Beschriftung)
    "blocked": ("wartet", "Wartet auf dich"), "review_ready": ("pruefen", "Zum Prüfen"),
    "completed": ("erledigt", "Erledigt"), None: ("ohne", "Ohne Status"),
}


def scope_ordner():
    treffer = glob.glob(os.path.join(APP, "claude-code-sessions", "*", "*", "local_*.json"))
    if not treffer:
        sys.exit("Keine Sitzungen gefunden unter " + APP)
    return max({os.path.dirname(t) for t in treffer}, key=lambda d: len(os.listdir(d)))


def abschnitte(scope):
    """Abschnitte der Seitenleiste; ohne Abschnitte (oder bei anderem App-Format) einfach keine."""
    org, konto = scope.split(os.sep)[-2:]
    try:
        with open(os.path.join(APP, "claude_desktop_config.json"), encoding="utf-8") as c:
            prefs = json.load(c)["preferences"]["epitaxyPrefs"]
        gs = prefs.get("dframe-group-scopes", {}).get(f"{org}/{konto}", {})
        namen = {g["id"]: g["name"] for g in gs.get("groups", [])}
        reihen = prefs.get("dframe-code-sections", {}).get(f"{org}/{konto}", {}).get("sections", [])
        folge = [s["name"] for s in sorted(reihen, key=lambda s: s.get("order", 0)) if s.get("kind") == "manual"]
        zuordnung = {k.split(":", 1)[1]: namen.get(v) for k, v in gs.get("assignments", {}).items()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError):
        return {}, []
    return zuordnung, folge


def zeit(ms):
    return dt.datetime.fromtimestamp(int(ms) / 1000)


def tag_titel(d):
    return f"{TAGE[d.weekday()]}, {d.day}. {MONATE[d.month - 1]} {d.year}"


# Die App-Dateien sind groß (4 s für alle); nur geänderte neu lesen, der Rest kommt aus dem Zwischenspeicher.
CACHE = os.path.join(DATEN, ".cache.json")
FELDER = ("sessionId", "isArchived", "title", "spawnedFrom", "postTurnSummary", "turnWrapUp",
          "lastActivityAt", "createdAt", "scheduledTaskId")


def lade():
    scope = scope_ordner()
    zuordnung, folge = abschnitte(scope)
    try:
        with open(CACHE) as c:
            alt = json.load(c)
    except (OSError, ValueError):
        alt = {}
    if not isinstance(alt, dict):
        alt = {}
    sitzungen, neu = {}, {}
    for f in glob.glob(os.path.join(scope, "local_*.json")):
        try:
            st = os.stat(f)
            mt = [st.st_mtime_ns, st.st_size]  # Zeit und Größe, falls die App binnen derselben Zeit neu schreibt
            e = alt.get(f)
            if isinstance(e, list) and len(e) == 2 and e[0] == mt and isinstance(e[1], dict):
                m = e[1]
            else:
                with open(f) as d:
                    voll = json.load(d)
                m = {k: voll.get(k) for k in FELDER}
        except (OSError, ValueError):
            continue
        neu[f] = [mt, m]
        if m.get("isArchived") or not m.get("sessionId"):
            continue
        sitzungen[m["sessionId"]] = m
    try:  # atomar ersetzen, weil mehrere Chats gleichzeitig lesen
        os.makedirs(DATEN, exist_ok=True)
        tmp = f"{CACHE}.{os.getpid()}"
        with open(tmp, "w") as c:
            json.dump(neu, c)
        os.replace(tmp, CACHE)
    except OSError:
        pass

    def gruppe(sid, tiefe=0):
        if zuordnung.get(sid):
            return zuordnung[sid]
        m = sitzungen.get(sid, {})
        titel = (m.get("title") or "").lower()
        for name, muster in REGELN:
            if re.search(muster, titel):
                return name
        eltern = (m.get("spawnedFrom") or {}).get("sessionId")
        if eltern and eltern in sitzungen and tiefe < 5:
            return gruppe(eltern, tiefe + 1)
        return "Ohne Abschnitt"

    zeilen, laeufe = [], {}
    for sid, m in sitzungen.items():
        p = m.get("postTurnSummary") if isinstance(m.get("postTurnSummary"), dict) else {}
        key, label = STATUS.get(p.get("status_category"), STATUS[None])
        notiz = ((m.get("turnWrapUp") or {}).get("description") if isinstance(m.get("turnWrapUp"), dict) else "") \
            or p.get("needs_action") or p.get("status_detail") or ""
        z = dict(id=sid, titel=m.get("title") or "(ohne Titel)", zeit=zeit(m.get("lastActivityAt") or m.get("createdAt")),
                 status=key, label=label, notiz=notiz, aufgabe=m.get("scheduledTaskId"))
        if z["aufgabe"]:  # je geplante Aufgabe nur den neuesten Lauf zeigen
            alt = laeufe.get(z["aufgabe"])
            if not alt or z["zeit"] > alt["zeit"]:
                laeufe[z["aufgabe"]] = z
        else:
            z["gruppe"] = gruppe(sid)
            zeilen.append(z)
    return zeilen, sorted(laeufe.values(), key=lambda z: z["zeit"], reverse=True), folge


def zeile_html(z):
    e = html.escape
    return (f'<a class="zeile" data-status="{z["status"]}" href="claude://claude.ai/epitaxy/{e(z["id"])}">'
            f'<span class="uhr">{z["zeit"]:%H:%M}</span>'
            f'<span class="text"><span class="titel">{e(z["titel"])}</span>'
            + (f'<span class="notiz">{e(z["notiz"][:220])}</span>' if z["notiz"] else "")
            + f'</span><span class="pille {z["status"]}">{z["label"]}</span></a>')


def block_html(name, farbe, zeilen, offen_auf=True):
    zeilen = sorted(zeilen, key=lambda z: z["zeit"], reverse=True)
    offen = sum(z["status"] in ("wartet", "pruefen") for z in zeilen)
    teile, tag = [], None
    for z in zeilen:
        if z["zeit"].date() != tag:
            tag = z["zeit"].date()
            teile.append(f'<h3 class="tag">{tag_titel(z["zeit"])}</h3>')
        teile.append(zeile_html(z))
    return (f'<details class="kunde" style="--farbe:{farbe}"{" open" if offen_auf else ""}>'
            f'<summary><span class="punkt"></span><span class="name">{html.escape(name)}</span>'
            f'<span class="zahl">{len(zeilen)} Chats</span>'
            + (f'<span class="zahl offen">{offen} offen</span>' if offen else "")
            + f'<span class="zahl">zuletzt {TAGE[zeilen[0]["zeit"].weekday()][:2]}, {zeilen[0]["zeit"]:%d.%m.}</span>'
            f'</summary><div class="inhalt">{"".join(teile)}</div></details>')


LAEUFE = "Geplante Aufgaben (letzter Lauf je Aufgabe)"


def gruppiert(zeilen, laeufe, folge):
    """-> [(name, farbe, zeilen)] in Seitenleisten-Reihenfolge; dieselbe Farbe auf Seite und in der Mod."""
    gruppen = {}
    for z in zeilen:
        gruppen.setdefault(z["gruppe"], []).append(z)
    reihenfolge = [g for g in folge if g in gruppen] + sorted(g for g in gruppen if g not in folge and g != "Ohne Abschnitt")
    if "Ohne Abschnitt" in gruppen:
        reihenfolge.append("Ohne Abschnitt")
    out = [(g, FARBEN[i % len(FARBEN)], sorted(gruppen[g], key=lambda z: z["zeit"], reverse=True))
           for i, g in enumerate(reihenfolge)]
    return out + ([(LAEUFE, "#8a8f98", laeufe)] if laeufe else [])


def als_json(zeilen, laeufe, folge):
    return {"gruppen": [{"name": g, "farbe": f, "chats": [
        {"id": z["id"], "titel": z["titel"], "tag": tag_titel(z["zeit"]), "uhr": f'{z["zeit"]:%H:%M}',
         "status": z["status"], "notiz": z["notiz"][:160]} for z in zs]} for g, f, zs in gruppiert(zeilen, laeufe, folge)]}


def seite(zeilen, laeufe, folge):
    bloecke = [block_html(g, f, zs, offen_auf=g != LAEUFE) for g, f, zs in gruppiert(zeilen, laeufe, folge)]
    alle = zeilen + laeufe
    zaehl = {k: sum(z["status"] == k for z in alle) for k in ("wartet", "pruefen", "erledigt", "ohne")}
    jetzt = dt.datetime.now()
    return VORLAGE.format(
        stand=f"{TAGE[jetzt.weekday()]}, {jetzt:%d.%m.%Y, %H:%M} Uhr", gesamt=len(alle),
        wartet=zaehl["wartet"], pruefen=zaehl["pruefen"], erledigt=zaehl["erledigt"], ohne=zaehl["ohne"],
        bloecke="\n".join(bloecke))


VORLAGE = """<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Chat-Übersicht</title>
<style>
:root {{ --grund:#111214; --flaeche:#1a1c1f; --linie:#2a2d31; --text:#ececec; --leise:#9a9ea6;
  --wartet:#ff6b5a; --pruefen:#f2b33d; --erledigt:#3fbf7f; --ohne:#6f747c; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--grund); color:var(--text);
  font:15px/1.45 -apple-system, BlinkMacSystemFont, "SF Pro Text", "Helvetica Neue", sans-serif; }}
main {{ max-width:980px; margin:0 auto; padding:32px 20px 80px; }}
h1 {{ font-size:28px; font-weight:800; letter-spacing:-0.02em; margin:0 0 4px; }}
.stand {{ color:var(--leise); margin:0 0 20px; }}
.leiste {{ position:sticky; top:0; z-index:2; background:var(--grund); padding:12px 0; display:flex; flex-wrap:wrap; gap:8px;
  border-bottom:1px solid var(--linie); margin-bottom:16px; }}
.leiste button {{ font:inherit; color:var(--text); background:var(--flaeche); border:1px solid var(--linie);
  border-radius:8px; padding:6px 12px; cursor:pointer; }}
.leiste button[aria-pressed="true"] {{ border-color:var(--text); }}
.leiste button:focus-visible, .zeile:focus-visible, summary:focus-visible {{ outline:2px solid #fff; outline-offset:2px; }}
.leiste input {{ flex:1; min-width:200px; font:inherit; color:var(--text); background:var(--flaeche);
  border:1px solid var(--linie); border-radius:8px; padding:6px 12px; }}
.punkt-s {{ display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:6px; }}
details.kunde {{ border-left:4px solid var(--farbe); background:var(--flaeche); border-radius:8px; margin:0 0 14px; }}
summary {{ list-style:none; cursor:pointer; display:flex; align-items:center; gap:12px; padding:14px 16px; flex-wrap:wrap; }}
summary::-webkit-details-marker {{ display:none; }}
.punkt {{ width:12px; height:12px; border-radius:50%; background:var(--farbe); flex:none; }}
.name {{ font-size:18px; font-weight:700; color:var(--farbe); letter-spacing:-0.01em; }}
.zahl {{ color:var(--leise); font-size:13px; }}
.zahl.offen {{ color:var(--wartet); font-weight:600; }}
.inhalt {{ padding:0 16px 12px; }}
h3.tag {{ font-size:13px; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:var(--farbe);
  margin:14px 0 4px; padding-top:10px; border-top:1px solid var(--linie); }}
h3.tag:first-child {{ border-top:0; padding-top:0; }}
.zeile {{ display:flex; gap:12px; align-items:flex-start; padding:8px 6px; border-radius:6px; color:inherit; text-decoration:none; }}
.zeile:hover {{ background:#22252a; }}
.uhr {{ color:var(--leise); font-variant-numeric:tabular-nums; width:42px; flex:none; padding-top:1px; }}
.text {{ flex:1; min-width:0; }}
.titel {{ display:block; font-weight:600; }}
.notiz {{ display:block; color:var(--leise); font-size:13px; }}
.pille {{ flex:none; font-size:12px; font-weight:600; padding:2px 9px; border-radius:999px; border:1px solid currentColor; }}
.pille.wartet {{ color:var(--wartet); }} .pille.pruefen {{ color:var(--pruefen); }}
.pille.erledigt {{ color:var(--erledigt); }} .pille.ohne {{ color:var(--ohne); }}
.zeile[data-status="erledigt"] .titel, .zeile[data-status="ohne"] .titel {{ font-weight:500; color:#cfd2d6; }}
.versteckt {{ display:none !important; }}
</style></head><body><main>
<h1>Chat-Übersicht</h1>
<p class="stand">Stand: {stand} · {gesamt} Chats in der App (ohne Archiv) ·
<span class="punkt-s" style="background:var(--wartet)"></span>{wartet} warten auf dich ·
<span class="punkt-s" style="background:var(--pruefen)"></span>{pruefen} zum Prüfen ·
<span class="punkt-s" style="background:var(--erledigt)"></span>{erledigt} erledigt ·
<span class="punkt-s" style="background:var(--ohne)"></span>{ohne} ohne Status</p>
<div class="leiste" role="toolbar" aria-label="Filter">
<button data-filter="alle" aria-pressed="true">Alle</button>
<button data-filter="offen" aria-pressed="false">Nur offene</button>
<button data-filter="erledigt" aria-pressed="false">Nur erledigte</button>
<input type="search" placeholder="Suchen, z. B. Angebot" aria-label="Chats durchsuchen">
</div>
{bloecke}
</main>
<script>
const knoepfe = document.querySelectorAll('.leiste button'), suche = document.querySelector('.leiste input');
let filter = 'alle';
function anwenden() {{
  const q = suche.value.trim().toLowerCase();
  document.querySelectorAll('details.kunde').forEach(k => {{
    let sichtbar = 0;
    k.querySelectorAll('.zeile').forEach(z => {{
      const s = z.dataset.status;
      const passt = (filter === 'alle' || (filter === 'offen' ? (s === 'wartet' || s === 'pruefen') : s === 'erledigt'))
        && (!q || z.textContent.toLowerCase().includes(q));
      z.classList.toggle('versteckt', !passt); if (passt) sichtbar++;
    }});
    k.querySelectorAll('h3.tag').forEach(h => {{
      let n = h.nextElementSibling, da = false;
      while (n && n.classList.contains('zeile')) {{ if (!n.classList.contains('versteckt')) da = true; n = n.nextElementSibling; }}
      h.classList.toggle('versteckt', !da);
    }});
    k.classList.toggle('versteckt', !sichtbar);
    if (q || filter !== 'alle') k.open = true;
  }});
}}
knoepfe.forEach(b => b.addEventListener('click', () => {{
  filter = b.dataset.filter; knoepfe.forEach(x => x.setAttribute('aria-pressed', x === b)); anwenden();
}}));
suche.addEventListener('input', anwenden);
</script></body></html>"""

if __name__ == "__main__":
    zeilen, laeufe, folge = lade()
    assert all("gruppe" in z for z in zeilen)
    if "--json" in sys.argv:  # für die Mod „kunden-chats“
        json.dump(als_json(zeilen, laeufe, folge), sys.stdout, ensure_ascii=False)
        sys.exit(0)
    os.makedirs(os.path.dirname(ZIEL), exist_ok=True)
    with open(ZIEL, "w", encoding="utf-8") as f:
        f.write(seite(zeilen, laeufe, folge))
    print(f"{len(zeilen)} Chats und {len(laeufe)} geplante Aufgaben -> {ZIEL}")
    if "--oeffnen" in sys.argv:
        subprocess.run(["open", ZIEL], check=False)

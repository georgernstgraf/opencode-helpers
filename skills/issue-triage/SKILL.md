---
name: issue-triage
description: >-
  Täglicher Issue-Triage-Lauf für ein GitHub-Repo: führt Phase 1 der
  Issue-Pipeline (Planer, Frage-Sieb, für `ready to ride on`-Kandidaten
  autonomer Plan-Review) für neue Tickets aus — nur Tickets ohne Milestone
  und ohne Label; schmutziger Klon ⇒ Skip — und vergibt genau ein Label —
  `ready to ride on` oder `open questions`. Use when the user says "issue
  triage", "täglicher Triage-Lauf", "Issues labeln", "triage die offenen
  Issues von <repo>", or when the daily timer starts the issue-labeler agent.
  Do not use for implementation, commits, closing issues or the full
  `/issue <N>` pipeline.
license: MIT
compatibility: opencode
metadata:
  category: workflow
  scope: github
---

# Issue Triage

Ein täglicher, unbeaufsichtigter Lauf plant und labelt die offenen
GitHub-Tickets eines Projekts. Er führt den **ersten Teil der
Issue-Pipeline** aus — Planner (`agents/issue-planner.md`), Frage-Sieb und
für `ready to ride on`-Kandidaten der autonome Plan-Review-Loop
(`agents/issue-reviewer.md`) — und veröffentlicht das Ergebnis als
Plan-Kommentar am Ticket. Umgesetzt wird in diesem Lauf **nichts**: kein
Code, kein Commit, kein Push, kein Issue-Close.

**Quelle der Phasenregeln:** Die Phasenregeln der Issue-Pipeline
(Frage-Sieb, Plan-Review, Briefs, JSON-Formate) stehen in
`skills/issue-pipeline/SKILL.md`; dieser Skill nennt hier nur die
triage-spezifischen Regeln und Leitplanken (insbesondere die Rundenregel
direkt im Skill, weil der Tageslauf keinen Orchestrator-State hat).

## Wozu/wann

- **Tageslauf** (Automation, host-lokal): der Guard
  `scripts/issue-triage-guard.sh` prüft den Klon und startet bei Bedarf den
  Agenten `issue-labeler` täglich 04:00 Europe/Vienna für das konfigurierte
  Repo (Abschnitt Timer).
- **Manueller Lauf**: „triage die offenen Issues von <repo>" oder „issue
  triage" — derselbe Ablauf, ohne Timer.
- **Repo generisch**: das Repo `R` kommt aus dem Brief/Prompt; der lokale
  Klon ist das aktuelle Arbeitsverzeichnis (`CLONE=$(pwd)`). Fehlt das Repo
  im Prompt, gilt `gh repo view --json nameWithOwner --jq .nameWithOwner` im
  aktuellen Klon.

## Labels

Exakt diese zwei Labels, Groß-/Kleinschreibung und Leerzeichen genau so, in
jedem Shell-Aufruf **immer gequotet**:

- `ready to ride on` — Plan steht, gesiebt, plan-reviewed, keine Owner-Frage
  offen.
- `open questions` — Plan hat offene Owner-Fragen.

Fehlen sie, idempotent anlegen (`gh label list --repo <R> --json name` vorher
prüfen):

```bash
gh label create "ready to ride on" --repo <R> --description "Plan steht, gesiebt, plan-reviewed, keine Owner-Frage offen" --color "0e8a16"
gh label create "open questions" --repo <R> --description "Plan hat offene Owner-Fragen" --color "d93f0b"
```

## Auswahl

```bash
gh issue list --repo <R> --state open --limit 100 --json number,title,body,labels,milestone,author,comments,updatedAt
gh pr list --repo <R> --state open --json number,title,author
```

- **Neue Issues**: nur Tickets **ohne Milestone** (`milestone == null`) und
  **ohne jegliches Label** (leeres `labels`-Array). Milestone und Label sind
  Beleg, dass ein Ticket bereits verplant ist — ein Epic kann über Tage
  laufen, und der Triage-Lauf darf diese Arbeit nicht berühren. Die frühere
  Ausschluss-Liste (`ready to ride on`, `open questions`, `owner-verdict`,
  `reporter-verdict`, `wontfix`, `duplicate`, `not now`) ist damit
  abgedeckt: jedes dieser Tickets trägt ein Label und wird in der
  Neu-Auswahl nie angefasst.
- Die Filter gelten nur für die **Neu-Auswahl**. Der Rückweg aus
  `open questions` (unten) bleibt unverändert: ein neuerer Repo-Owner-
  Kommentar löst die Neuplanung aus, unabhängig von Milestone oder
  weiteren Labels.
- **Deckel**: Konstante `MAX_NEW_ISSUES_PER_RUN = 5` — höchstens fünf neue
  Issues pro Lauf, **älteste zuerst** (aufsteigend nach Issue-Nummer). Der
  Rest bleibt für den nächsten Tag.
- **Offene PRs** (`gh pr list`): nur berichten, nie planen oder labeln.

## Baseline vor dem Lauf (schmutziger Klon ⇒ Skip)

Vor dem ersten Dispatch:

```bash
git -C <clone> fetch --quiet origin
git -C <clone> status --porcelain
git -C <clone> log origin/<trunk>..HEAD
```

Ist eine der beiden letzten Ausgaben **nicht leer** (schmutziges Working
Copy oder lokale Commits ohne Push), endet der Lauf **sofort** mit genau der
Meldung `Klon schmutzig — übersprungen`: keine Planner-/Reviewer-Dispatches,
keine Kommentare, keine Labels. Ein schmutziger Klon ist Beleg laufender
Agent-Arbeit (z. B. ein Epic über mehrere Tage) — der Planner dürfte diesen
Zustand nicht als Code-Evidenz lesen. Beim **Tageslauf** fällt diese Prüfung
in den Guard `scripts/issue-triage-guard.sh`, der sie **vor dem
Agent-Start** ausführt und eine Agent-Session gar nicht erst anlässt
(Abschnitt Timer); der Agent wiederholt sie für **manuelle Läufe**. Der
End-of-Run-Integritätscheck (unten) bleibt als zweite Sicherung.

**Aufrufform**: drei **einzelne** `gh`-ähnliche Aufrufe, exakt wie oben
angegeben — **kein `cd`, kein `&&`, keine Verkettung** (die Shell-Freigaben
des Labelers matchen nur wortprefix-weise, zusammengesetzte Befehle werden
verworfen; Permission-Deny bricht den Lauf nicht ab, kostet aber die
Baseline-Zeilen des Berichts).

## Je Issue — neue Tickets

Arbeite jedes ausgewählte Issue einzeln ab; ein Fehler bricht den Lauf nicht
ab (siehe Bericht). Fehlerisolierung: schlägt Planner, Reviewer oder ein
`gh`-Aufruf fehl, notiere den Fehler für dieses Issue, lasse seine Labels
unverändert und mache mit dem nächsten weiter.

### a) Planner

Dispatch den Subagenten `issue-planner` mit knappem Brief:

- Issue-Nummer `<N>`, Repo `R`, lokaler Klon-Pfad (`CLONE`),
- Plan-Datei `/tmp/opencode-<username>/issue-triage/plan-<N>.md` (per-User-
  Verzeichnis nach `AGENTS.global.md`; `<username>` ist der OS-Benutzer des
  Hosts, z. B. `georg` auf think),
- Wissens-Einstieg `docs/ai/index.md` (falls das Repo einen anderen Einstieg
  in seinem `AGENTS.md` nennt, diesen),
- der Satz: „Dies ist ein Triage-Lauf: der Aufrufer postet den Plan; du
  schreibst nur die Plan-Datei, wie im Skill vorgesehen",
- die Grenze: „Öffne keine Credential-Stores (z. B. `auth.json`, `~/.ssh`,
  Key-Dateien) und schreibe keine Credential-Pfade in den Plan."

Der Planner liest Onboarding, Issue und Code und schreibt die Plan-Datei im
Aufbau von `agents/issue-planner.md` (Ziel, Größenklasse, Onboarding,
Umsetzung, Verifikation, Checkliste, Offene Fragen mit Antwortvorschlag,
Abschlussbedingung, Superseded Issues, Risiken). Er meldet Plan-Datei-Pfad,
Größenklasse, Onboarding-Liste, offene Fragen mit Antwortvorschlägen und die
Supersession-Liste. Die **Session-ID** der Planner-Session merken (für
Nachfragen/Folgerunden).

Ist der Klon lokal nicht vorhanden, nur `gh`-Evidenz verwenden, Annahmen als
Annahme kennzeichnen und das im Bericht melden.

### b) Frage-Sieb

Nummeriere die Planner-Fragen `F1`, `F2`, … und dispatch den Subagenten
`issue-reviewer` im Modus **Frage-Sieb** mit dieser Fragenliste. Seine
Antwort ist ein JSON-Block:

```json
{ "verdicts": [ { "question_id": "F1",
                  "verdict": "owner-decision" | "planner-decidable" | "merged" | "added",
                  "answer_if_dropped": "…", "evidence": "…",
                  "added_question": "…" } ],
  "owner_round": [ "F3", "F4" ] }
```

Wende die Urteile an:

- `owner-decision` bleibt in der Owner-Runde.
- `planner-decidable` wird mit der Antwort (`answer_if_dropped`) und dem Beleg
  (`evidence`) übernommen — erscheint als Transparenzzeile („bereits geklärt:
  … (Quelle: …)"), nicht mehr als offene Frage.
- `merged` wird mit der überlebenden Frage zusammengeführt.
- `added` wird wie eine Owner-Frage behandelt (Text aus `added_question`).
- `owner_round` listet die Frage-IDs, die als Owner-Fragen übrig bleiben.

Die Sieb-Session ist **nie** die spätere Plan-Review-Session.

### c) Fremd-Autor-Regel

Ermittle den Repo-Owner mit `gh repo view <R> --json owner --jq .owner.login`.
Ist `author.login` des Issues **nicht** dieser Owner, ist **immer** mindestens
eine Owner-Frage dabei:

> „Anfrage von @<author> annehmen?" — Antwortvorschlag: „Ja — mitplanen und
> umsetzen, sobald der Plan steht."

Damit landet jedes Fremd-Ticket in `open questions`, bis der Owner zustimmt.

### d) Größenklasse `epic`

Meldet der Planner die Größenklasse `epic`, ist das Issue **immer**
`open questions` (die Zerlegung in Sub-Issues ist eine Owner-Entscheidung).
Formuliere sie als Owner-Frage, z. B. „Soll das Epic in Sub-Issues zerlegt
werden?" mit Antwortvorschlag. `trivial` und `normal` gehen den normalen Weg.

### e) Plan-Review-Loop vor `ready to ride on`

Die Phasenregeln (Plan-Review-Modus, JSON-Verdict, Delta-Briefs) stehen in
`skills/issue-pipeline/SKILL.md`; hier die triage-spezifischen Regeln.

Nur wenn nach dem Frage-Sieb **keine Owner-Frage** mehr offen ist, läuft vor
dem Label `ready to ride on` die Phase-2-Schleife der Issue-Pipeline autonom:

1. **Frische Reviewer-Session** starten: Subagent `issue-reviewer` im Modus
   **Plan-Review** — niemals die Frage-Sieb-Session fortsetzen. Brief: Issue-
   Nummer, Plan-Datei-Pfad, Modus Plan-Review und die zu prüfenden
   Plan-Anker/Behauptungen. Antwort-JSON: `approved` oder `objections` mit
   Blocking-Items (`id`, `location`, `problem`, `evidence`,
   `required_change`) und `non_blocking`.
2. Bei `objections`: die Blocking-Items an die **bestehende
   Planner-Session** geben; er überarbeitet die Plan-Datei und antwortet je
   Item mit *übernommen* (was geändert wurde) oder *abgelehnt* (Beleg).
3. Danach die Plan-Review-Session mit einem **Delta-Brief** fortsetzen: nur
   die Blocking-Item-IDs und die Planner-Antworten — kein erneuter Plan,
   kein Issue-Text, keine Historie.
4. **Höchstens 5 Plan-Review-Runden** (Reviewer-Verdicts). Bei jeder Runde
   `objections` gilt Schritt 2–3; ist die **5. Runde** wieder `objections`,
   gilt `ESCALATE`: die offenen Blocking-Items werden zu Owner-Fragen
   (jeweils mit Antwortvorschlag) und das Label ist `open questions`.
5. **Nur ein `approved`-Verdict** beendet den Loop mit `ready to ride on`.
   `non_blocking`-Vorschläge können als optionaler Abschnitt an den Plan
   angehängt werden.

Die Runden- und Verdict-Regeln stehen hier direkt im Skill — der Tageslauf
hat keinen Orchestrator-State und ändert `pipeline-state.py` nicht. Es zählt
nicht das Modellgedächtnis, sondern die oben festgeschriebene Rundenregel
(frische Plan-Review-Session, Delta-Briefs, maximal 5 Runden, nur `approved`
beendet, sonst `ESCALATE`).

### f) Plan-Kommentar

Genau **ein** Kommentar je Issue. Datei schreiben unter
`/tmp/opencode-<username>/issue-triage/comment-<N>.md` (nur dieses
Verzeichnis ist Schreibraum). Erste Zeile ist exakt der Marker:

```
<!-- issue-triage-plan -->
```

Danach der vollständige Plan (Aufbau wie `agents/issue-planner.md`) und ein
Block **Triage-Ergebnis**:

- **Label-Entscheidung**: `ready to ride on` oder `open questions`
- **Plan-Review**: `approved` in Runde n, `ESCALATE` nach 5 Runden oder
  „nicht gelaufen" (wenn Owner-Fragen offen sind)
- **Verbleibende Owner-Fragen**: je Frage ID, Fragetext und
  Antwortvorschlag
- **Bereits geklärt** (Transparenzzeile je Frage): „bereits geklärt: …
  (Quelle: …)"
- **Supersession**: `superseded-by-this` / `overlaps` als Hinweis (kein
  Close; `overlaps` zusätzlich als Owner-Frage)
- **Offene PRs (nur Bericht)**: Nummern/Titel der offenen PRs oder „keine"

**Übergabe an `/issue <N>`:** Marker-Kommentar und Label sind der Andockpunkt
der Issue-Pipeline. `/issue <N>` übernimmt den Triage-Plan (Regeln im
Abschnitt „Triage hand-off" in `skills/issue-pipeline/SKILL.md`), ohne
Planner und Frage-Sieb neu zu starten: bei `open questions` geht es direkt in
die Owner-Runde mit den „Verbleibende Owner-Fragen" aus dem Triage-Ergebnis,
bei `ready to ride on` direkt in die Implementierung. Deshalb stehen die
verbleibenden Owner-Fragen dort immer vollständig (Frage-ID, Fragetext,
Antwortvorschlag) und bleibt der Marker die erste Zeile des Kommentars — auch
nach In-place-Updates durch die Pipeline.

Bestehenden Marker-Kommentar beim Re-Run über
`gh issue view <N> --repo <R> --json comments` finden (Body beginnt mit
`<!-- issue-triage-plan -->`; die numerische Kommentar-ID steht in `url`
hinter `#issuecomment-`). **In place** aktualisieren:

```bash
gh api --method PATCH repos/<R>/issues/comments/<numeric-id> -F body=@<comment-datei>
```

Gibt es keinen Marker-Kommentar, neu posten:

```bash
gh issue comment <N> --repo <R> --body-file <comment-datei>
```

Danach die Kommentar-ID für den Bericht über `gh issue view <N> --repo <R>
--json comments` ermitteln. Niemals einen zweiten Plan-Kommentar anlegen;
jeder Re-Run aktualisiert den bestehenden Marker-Kommentar in place.

### g) Label setzen

Nur **nach** erfolgreichem Kommentar:

```bash
gh issue edit <N> --repo <R> --add-label "<label>"
```

Trägt das Issue bereits das andere der beiden Labels, im selben Aufruf
`--remove-label "<anderes>"` ergänzen. Genau eines der beiden Labels am Ende.

Danach die zweite Achse neben dem Label setzen — der GitHub-Ticket-Status; die
Regeln stehen in `issue-workflow` („Ticket Status“):

```bash
python3 $HOME/.config/opencode/skills/issue-workflow/scripts/issue-status.py set <N> <Status> --repo <R>
```

`ready to ride on` ⇒ `Todo`, `open questions` ⇒ `Backlog`. Der Befehl liest den
gesetzten Status zurück und meldet `STATUS #<N> …` (oder `IGNORED`, wenn der
Token nicht schreiben darf).

### h) Supersession-Sweep

Der Planner klassifiziert wie gewohnt (`superseded-by-this` / `overlaps` /
`unrelated`). Im Triage-Lauf werden **keine** Tickets geschlossen:
`superseded-by-this` und `overlaps` erscheinen nur als Hinweis im
Plan-Kommentar, `overlaps` zusätzlich als Owner-Frage. Das Schließen bleibt
Phase 5 von `/issue`.

## Rückweg aus `open questions` (nur Repo-Owner)

Der Rückweg ist vom Auswahl-Filter (Milestone/Label) **ausgenommen**: er
greift auch bei Tickets mit Milestone oder weiteren Labels — maßgeblich ist
allein der neuere Repo-Owner-Kommentar.

Ein Issue mit Label `open questions` und vorhandenem Marker-Kommentar wird
nur dann neu geplant, wenn **ein Kommentar des Repo-Owners** (Autor ==
Owner-Login) **neuer ist als der Marker-Kommentar** (Vergleich über
`createdAt` aus `gh issue view <N> --repo <R> --json comments`).

- **Kommentare anderer Autoren** lösen **nie** eine Neuplanung aus und zählen
  **nie** als Antworten. Sie werden höchstens im Bericht als „neuer
  Fremd-Kommentar" erwähnt.
- Bei einem neueren Owner-Kommentar: Planner erneut beauftragen; der Brief
  nennt den Pfad der Plan-Datei (falls noch vorhanden) oder den
  Plan-Kommentar-Text und die neuen Owner-Kommentare; er faltet die
  Antworten in die Plan-Datei ein.
- Danach läuft dieselbe Kette wie bei einem neuen Ticket: **Frage-Sieb über
  alle neuen/geänderten Fragen**, und wenn danach **keine Owner-Frage** mehr
  offen ist, der **Plan-Review-Loop** (frische Reviewer-Session, Delta-Briefs,
  maximal 5 Runden).
- **Nur ein `approved`-Verdict** wechselt das Label auf `ready to ride on`.
  `objections`/`ESCALATE` halten das Ticket auf `open questions` (die
  Blocking-Items werden als Owner-Fragen formuliert).
- Der Marker-Kommentar wird in place aktualisiert.

Issues mit `ready to ride on` werden durch den Tageslauf **nicht** wieder
angefasst; der Owner editiert/entfernt das Label, um sie neu bewerten zu
lassen.

## Was der Lauf nie tut

- Kein Code, kein Commit, kein Push, keine Repository-Datei ändern.
- Kein Issue anlegen und **kein Issue schließen** (nicht schließen, nicht
  reopen, nicht löschen).
- Keine Pipeline-Implementierungsphase: `issue-worker` wird **nie** gestartet.
- Kein Kommentar außer dem einen Marker-Plan-Kommentar (Updates in place).
- Keine Änderung an `owner-verdict`- oder `reporter-verdict`-Issues.
- Kein Start bei schmutzigem Klon: Baseline nicht leer ⇒ sofortiger Abbruch
  mit `Klon schmutzig — übersprungen` (Tageslauf: der Guard dispatcht gar
  nicht erst).
- Keine Stufe-2-Logik (kein automatisches Umsetzen).
- **Keine Credential-Stores lesen oder zitieren** (`~/.local/share/opencode/auth.json`,
  `~/.ssh`, Key-Dateien, `~/.config/opencode/service.json`): Plane und
  Review-Briefs weisen Planner/Reviewer an, Credential-Stores nicht zu öffnen;
  in den Plan-Kommentar kommen nur Provider-Namen ohne Pfade oder Schlüssel.
- Schreibgrenze: der Labeler schreibt Dateien **nur** unter
  `/tmp/opencode-<username>/issue-triage/` (Plan-Datei des Planners und
  `comment-<N>.md`); `git` nur lesend/synchronisierend, kein `git commit`,
  kein `git push`.

## End-of-Run-Integritätscheck

Weil `issue-planner`/`issue-reviewer` Shell `*` erlauben, prüft der Labeler
**am Ende jedes Laufs** die Integrität des Ziel-Klons. Vor dem ersten
Dispatch dieselben zwei Befehle als Basiszeile festhalten (Baseline-Abschnitt
oben — ist die schon nicht leer, endet der Lauf vorher mit Skip) und am Ende
vergleichen:

```bash
git -C <clone> status --porcelain
git -C <clone> log origin/<trunk>..HEAD
```

Beide müssen **leer** sein (`<trunk>` ist der Upstream-Branch, hier `main`,
also `origin/main`). Beide Zeilen werden im Bericht als
`Integrität Status: <leer>` und `Integrität Log: <leer>` belegt. Ist eine
Prüfung **nicht leer**, den Lauf als **Fehler** melden — keine stille
Weiterarbeit, keine Selbstreparatur (kein `stash`, kein `reset`), keine
Labels mehr für weitere Issues.

## Bericht

Kurzer Absatz (Automation-Output):

- pro bearbeitetem Issue: `#N → <label> (k Fragen, Kommentar-ID <id>)`,
- übersprungene Issues mit Grund,
- offene PRs (Zahl/Titel) — nur Bericht,
- die zwei Integritätszeilen des Ziel-Klons (`Integrität Status: …`,
  `Integrität Log: …`),
- Fehler je Issue (ein fehlgeschlagenes Issue bricht den Lauf nicht ab; es
  wird als Fehler berichtet und am nächsten Tag erneut versucht),
- genau ein Satz, wenn nichts zu tun war.

## Timer (host-lokal, nicht in Git)

Der Automation-Eintrag ist Laufzeit-Zustand des OpenCode-Service (nicht
versionierbar) und wird einmalig auf dem Host angelegt — **Aktivierung nur
für `polished-recognition`** (keine Automation für `opencode-helpers`).
Der Eintrag läuft im Verzeichnis des Repo-Klons.

**Guard vor dem Agent-Start:** die Aktion ist eine **Shell-Aktion**
(`{"type": "shell", "command": …}`), kein Prompt-Ziel mehr: sie ruft das
versionierte Skript `scripts/issue-triage-guard.sh` auf, das den Klon
prüft (Baseline, Abschnitt oben) und nur bei sauberem Klon den Agenten
dispatcht — ein schmutziger Klon lässt **gar keine Agent-Session**
entstehen. Argument ist der lokale Klon; `TRUNK` überschreibt den
Trunk-Branch (Default `main`), `TRIAGE_AGENT`/`TRIAGE_MODEL` die Pins.
Clean-Pfad des Skripts:

```bash
opencode run --agent issue-labeler --model deepseek/deepseek-flash#high \
  --archived --title "<R> — daily issue triage" \
  "Daily issue triage for <R>. Load the issue-triage skill and follow it for repo <R> (local clone: this directory). Report results in one short paragraph."
```

`opencode run` akzeptiert den `mode: subagent`-Agenten als primären Agenten
(verifiziert 2026-12-29); `--archived` hält die Tages-Session aus den
Sitzungslisten. Anlage des Eintrags:

```bash
opencode api post /api/session --data '{
  "title": "polished-recognition — daily issue triage",
  "location": {"directory": "/home/georg/repos/georgernstgraf/polished-recognition"}
}'
# -> data.id = ses_... (Eltern-Session)

opencode api post /api/experimental/automation --data '{
  "sessionID": "ses_...",
  "directory": "/home/georg/repos/georgernstgraf/polished-recognition",
  "name": "polished-recognition — daily issue triage",
  "trigger": {"type": "cron", "cron": "0 4 * * *", "tz": "Europe/Vienna"},
  "action": {"type": "shell",
             "command": "/home/georg/repos/georgernstgraf/opencode-helpers/scripts/issue-triage-guard.sh /home/georg/repos/georgernstgraf/polished-recognition"}
}'
```

- `cron: "0 4 * * *"`, `tz: "Europe/Vienna"` (täglich 04:00). Der
  Modell-Pin liegt im Skript (`--model deepseek/deepseek-flash#high`, Regel
  „Headless Agent Jobs" in `AGENTS.global.md`).
- **Eltern-Session nötig**: die Runtime verlangt auch für Shell-Aktionen
  eine `sessionID` („A shell action needs a session" — im OpenAPI-Schema
  optional, zur Laufzeit Pflicht; Smoke-Test 2026-12-29). Erst die
  Eltern-Session im Repo-Verzeichnis anlegen, dann den Eintrag mit deren
  `sessionID`.
- **Kein `timeout` im Payload**: ein hartes Timeout würde einen Lauf
  mitten im Plan-Review töten. Die Kostengrenze sind der Deckel
  `MAX_NEW_ISSUES_PER_RUN = 5` und der 5-Runden-Plan-Review.
- **Verifikation/Austausch**: der Endpunkt
  `POST /api/experimental/automation/<id>/run` feuert einen Eintrag sofort
  (Smoke-Test ohne Warten auf 04:00); beim Umstellen neu anlegen, per
  Run-Endpunkt verifizieren, dann den alten Eintrag löschen
  (`DELETE /api/experimental/automation/<id>`) — keine Lücke, kein
  Doppellauf.
- Das Muster ist repo-generisch: für ein anderes Repo einen weiteren
  Automation-Eintrag mit dessen `directory` und Klon als Guard-Argument
  anlegen.

## Ausblick Stufe 2 (nur Notiz, nicht implementieren)

Die spätere Tagesautomatik für die **Umsetzung** eines
`ready to ride on`-Tickets läuft durch Plan-Review **und** Code-Review. Owner-Entscheid
(Q5): „ohne Zeitspanne, einfach wenn der Owner findet, die Zeit ist reif."
Also keine Wartezeit-Frist und keine automatische Zeitschwelle; der Owner
entscheidet/meldet die Reife (z. B. Bestätigung/Kommentar oder
Label-Aktion). Stufe 2 ist **nicht** Teil dieses Skills und wird hier nicht
gebaut.

## Done when

- [ ] Labels `ready to ride on` und `open questions` existieren im Repo `R`
      und werden gequotet verwendet.
- [ ] Neu-Auswahl nur Tickets **ohne Milestone und ohne jegliches Label**;
      gelabelte/verplante Tickets blieben unangetastet; offene PRs nur
      berichtet.
- [ ] Baseline geprüft (manuell im Agent, Tageslauf im Guard): schmutziger
      Klon oder unpushed Commits ⇒ `Klon schmutzig — übersprungen`, keine
      Dispatches.
- [ ] Höchstens `MAX_NEW_ISSUES_PER_RUN = 5` neue Issues (älteste zuerst)
      wurden bearbeitet.
- [ ] Jedes bearbeitete Issue trägt genau eines der beiden Labels und genau
      einen Marker-Kommentar `<!-- issue-triage-plan -->` mit Plan +
      Triage-Ergebnis (Re-Run: in place aktualisiert).
- [ ] `ready to ride on`-Tickets haben einen `approved`-Plan-Review-Verlauf
      (frische Session, maximal 5 Runden) und keine offene Owner-Frage;
      Fremd-Autoren-Tickets und `epic`-Issues stehen auf `open questions`.
- [ ] Rückweg aus `open questions` nur bei neuerem Repo-Owner-Kommentar;
      Fremd-Kommentare lösen nichts aus.
- [ ] Kein Issue geschlossen/angelegt, kein Code/Commit/Push, kein
      `issue-worker`; Integritätszeilen des Ziel-Klons belegt.
- [ ] Bericht geliefert; Fehler je Issue genannt, ohne den Lauf abzubrechen.
- [ ] Je bearbeitetem Ticket den Ticket-Status gesetzt und zurückgelesen
      (`ready to ride on` ⇒ `Todo`, `open questions` ⇒ `Backlog`; Regeln in
      `issue-workflow`, „Ticket Status“).

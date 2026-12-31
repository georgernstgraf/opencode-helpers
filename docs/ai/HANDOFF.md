---
type: Handoff
title: Handoff
description: Open tasks for the next session.
tags: [helpers, handoff]
generated: { by: opencode/knowledge-persistence, at: 2026-12-31T19:25:10Z }
status: stable
---
Open tasks:

1. [ ] #138+#181 Nachlauf **dell** (einziger offener Flotten-Host): Inline-Block
      `commands.tmpissue` steht noch in `dell:~/.config/opencode/opencode.json`
      (dell war am 2026-11-22 und am 2026-12-30 nicht erreichbar). Auf dem Host:
      Repo ziehen (aktuell ≥ `eeb8f08`), `~/.config/opencode/commands` →
      `opencode-helpers/commands` prüfen, Block entfernen, **dann
      `bash dotfiles/opencode/link.sh` (Fleet-Cutover, #181)**, dann
      `systemctl --user restart opencode.service` und
      `opencode api GET '/api/command?location[directory]=/home/georg'`
      gegenprüfen (Flotten-Stand: think/claw/elite/gregor/kik verifiziert;
      `opencode mcp list` → deepseek + sessions, zweiter Lauf wegen
      Stale-Quirk).
2. [x] `~/AGENTS.md` (unversioniert) nennt nur die `skills`/`agents`-Symlinks;
      die `commands`-Kette (seit #138) dort nachziehen, falls die Datei weiter
      gepflegt wird.
      Erledigt am 2026-12-31 in #185: `~/.config/opencode/commands` →
      `~/repos/georgernstgraf/opencode-helpers/commands` ist in `~/AGENTS.md`
      nachgezogen (vor Ort korrigiert, unversioniert); das zugehörige
      Host-Wissen zu elites `opencode.service` liegt in
      `~/svn/georg/docs/ai/` (r8137, r8139).

3. [ ] Policy observation: the continuous issue-awareness workflow
      (`AGENTS.global.md` + proactive commit/push) shipped 2026-09-15.
      Watch daily practice; tune the green-commit gate and auto-close
      criteria if commits land broken or issues close prematurely.

4. [ ] Credentials im SVN (infra) — canonical task lives in
      `~/svn/georg/docs/ai/HANDOFF.md` **Task 5**
      (consolidate → `svn:ignore` → history rewrite → rotation of all leaked
      secrets incl. infra private keys). This repo only contributed the SearXNG
      access-control half (nginx Basic-Auth + `8888` on `127.0.0.1` + wrapper
      credential) — that part is done. Track the SVN/secret work over there.

5. [ ] PMM (`GRG-PMM`) bleibt kanonische create-lesson-Referenz, nutzt aber
      weiterhin `<klasse>/prepared-lessons/` und das alte Ablagemodell. Bei
      nächster Gelegenheit auf die #90-Regeln angleichen (KM-Anforderung,
      `unterricht/prepared-lessons/`, Beamer-Boxen) — erst nach Rücksprache.

6. [ ] #92 Folge-Migration (lehrplan): Andere Repos tragen noch die alte
      Zweig-Fach-Ebene `unterricht/<ZWEIG>-<FACH>/` und ggf. `kompetenzmodule/`
      im Zweig-Ordner. Betroffen u. a. GRG-INFI (`unterricht/HWII-INFI/`,
      `infi-hwii/kompetenzmodule/`), GRG-WMC (`unterricht/WMC/` — dokumentierte
      Ausnahme für form-übergreifende Planung), GRG-SWP. Pro Repo als Befund
      melden und (nach Rücksprache) auf Fach-/Zweig-Ebene umstellen. Prüfen, ob
      `kompetenzmodule/` je Fach ans `lehrplan/`-Root wandert.
7. [x] claw: `/tmp/opencode/` gehört `catchlogx` (Modus 775, beobachtet
       2026-12-06) — Sessions des Users `georg` konnten dort keine
       Unterverzeichnisse anlegen. Erledigt am 2026-12-08 durch die Regel
       „Per-user temp directory“ in `AGENTS.global.md` (`/tmp/opencode-<username>`,
       #146); das Verzeichnis trägt inzwischen Modus 1777.
8. [x] Folge #146 → #147: Die Skills `orchestration`, `repograde`,
       `grading-shared`, `knowledge-assessment` und `knowledge-persistence`
       nennen noch `/tmp/opencode/...`. Auf das per-User-Verzeichnis
       (`/tmp/opencode-<username>`, Regel in `AGENTS.global.md`) umstellen.
       Erledigt 2026-12-18 in #147 (`00658e9`); Guard `tests/test_tmpdir_paths.py`.
9. [x] `pipeline-state.py` gegen fremde State-Files im geteilten per-User-
       `tmpdir` robust machen (Fund im Audit-Lauf #155, siehe PITFALLS).
       Erledigt 2026-12-15 in #158: `--repo/--issue` an allen State-Subkommandos,
       Einzeldatei-Fallback nur ohne Selektor, neues `archive`-Subkommando für
       Phase `closing` (Skill Phase 5 archiviert nach dem Close).
10. [ ] Skills `repograde` und `knowledge-assessment` leiten Zwischendateien
        nach `/tmp/opencode-<username>/`, legen das Verzeichnis aber nicht an
        (Review-Befund #147, N1): `mkdir -p -m 700` vor den Roster-Schritt
        setzen oder auf die Regel in `AGENTS.global.md` verweisen.
11. [ ] `matura-diplom-koll/.opencode/skills/matura-grade/SKILL.md:73`
        entpackt Abgaben noch nach `/tmp/opencode/...` (außerhalb #147, N4);
        in jenem Repo auf das per-User-Verzeichnis umstellen.
12. [ ] #174 Folge: `skills/issue-pipeline/SKILL.md` lässt beim leeren
        Frage-Sieb die Nutzerrunde ganz aus („Empty sieve → automatic
        ride-on … there is NO user round“), während projektspezifische
        Konventionen (z. B. `polished-recognition` CONVENTIONS.md:400-402 /
        AGENTS.md:107, Endplanungsstand 2026-12-21, `6b6c95f`) vor der
        Umsetzung eine Owner-Freigabe mit dem finalen Planstand verlangen.
        Die Runde mit der Ride-on/Veto-Frage darf auch bei leerem Sieb nicht
        ausfallen, wenn das Projekt Endplanungsstand verlangt.
13. [ ] #336 Folge (Stufe 2, bewusst nicht in #336 gebaut): Tagesautomatik
        für die **Umsetzung** eines `ready to ride on`-Tickets durch
        Plan-Review **und** Code-Review. Owner-Entscheid Q5: „ohne
        Zeitspanne, einfach wenn der Owner findet, die Zeit ist reif“ —
        keine Wartezeit-Frist, keine automatische Zeitschwelle; der Owner
        signalisiert die Reife (Bestätigung/Kommentar oder Label-Aktion).
        Offene PRs werden im Tageslauf nur berichtet; eine PR-Behandlung
        (planen/labeln) ist eine spätere Phase.
14. [ ] #336 Nebenbefund (Security): Im Smoke-Run las `issue-planner`
        `~/.local/share/opencode/auth.json`; der öffentliche #332-Kommentar
        nennt Pfad und vorhandene Provider-Keys (keine Schlüsselwerte,
        Pattern-Scan leer). Regel: Planner und Reviewer dürfen keine
        Credential-Stores öffnen (`~/.local/share/opencode/auth.json`,
        `~/.ssh`, Key-Dateien); Briefs in `issue-pipeline`/`issue-triage`
        entsprechend schärfen und eine Deny-Regel für Credential-Store-Reads
        in den Agenten prüfen (Shell-Reads sind derzeit nicht eingezäunt).

15. [ ] #181 Folge **swift** (Windows/NSSM, nur über VPN erreichbar):
        prüfen, wo Opencode dort die Config liest ( `%USERPROFILE%\.config\opencode`
        vs. AppData), Fleet-File dorthin symlinken/kopieren und
        `opencode mcp list` gegenprüfen; solange läuft swift ohne
        Fleet-Config weiter.

16. [ ] #185 **Rollout von `compact`.** Sessions sehen das Tool erst, nachdem
        der opencode-Server seine MCP-Server neu verbunden hat. **elite:** beim
        nächsten `systemctl --user restart opencode.service` ohne aktive
        Session (die experimentelle Route
        `POST /api/experimental/mcp/sessions/disconnect` + `/connect` ginge
        ohne Restart — Entscheidung des Owners). **Die übrigen Hosts:**
        zuerst der Repo-Pull; die Host-Schritte des `full-sync` decken beides.
17. [ ] #185 **`SESSION_FETCH_LIMIT`.** `sessions.list` / `find` holen nur
        die 200 jüngsten Sessions, obwohl die API mehr liefert (`limit=500` →
        alle; elite hatte am 2026-12-31 224). Die Konstante (eine Zeile)
        anheben, bevor eine resumed Pipeline eine Session dadurch verliert.
18. [ ] #185 **Recent-context-Budget nachmessen.** Die Kappe
        `RECENT_CONTEXT_BUDGET_TOKENS = 20000` ruht auf drei echten
        Kompaktierungen (GLM-Modelle, 1M-Fenster, ein Host). Dokumentiert
        OpenCode sein Budget oder tauchen andere Kontextfenster in der Flotte
        auf, ersetzt der dokumentierte Wert die Konstante.
19. [ ] #185 **Cross-Parent-Resume ist unverifiziert.** Der Triage-Hand-off in
        `skills/issue-pipeline/SKILL.md` dispatcht deshalb weiterhin einen
        frischen Planner. Erweist sich das Fortsetzen einer Kind-Session von
        einem anderen Elternteil als funktionierend, kann diese
        Planner-Session wie jede andere Rolle durch die
        Wiederverwendungs-Tabelle gehen.
20. [ ] #185 (niedrig) `tests/test_session_context_mcp.py` ohne `discover`
        lauffähig machen (Sibling-Import) — oder dokumentiert lassen.

Last updated: 2026-12-31.

## Erledigt am 2026-11-11 (Flotten-Nachzug)

- deepseek-search-Rollout abgeschlossen (think/claw/elite/dell; Schul-Hosts
  gregor/kik bewusst keylos). Der claw-Nebenbefund (Orphan-Server seit
  2026-10-17) ist erledigt: `opencode.service` läuft dort als `Type=oneshot`
  unter systemd (PPID = systemd --user, Cgroup `app.slice/opencode.service`).
- dell ist jetzt auch per SSH von claw erreichbar: claw-Pubkey
  (`SHA256:k8wWQ66…17GQ`, `georg@claw.graf.priv.at`) dauerhaft in
  `dell:~georg/.ssh/authorized_keys` (über think eingetragen, Eintrag bleibt).
- dell nachgezogen: Repo `d93acb0` → `5627852` (die `lehrplan`-
  Fachgruppen-Variante steckt bereits in `main`), Unit `Type=oneshot`/2.2.6
  aktiv, `Linger=yes`, `agents`/`skills`/`commands`-Symlinks vorhanden,
  `mcp.deepseek`-Overlay gesetzt (#116, #111).
- STT quality-first flottenweit: `whisper-large-v3` in `oc-tg-bot` +
  `oc-tg-bot-zazentimer` (claw), `oc-tg-bot-home` (think), `oc-tg-bot-dell`
  (dell) — Bots neu gestartet; gregor war schon korrekt (#46).
- writing-for-agents-Audit abgeschlossen: P4 (`568215c`, #133) ergänzt
  `## Done when` + Trigger-Branches in 17 Skills, und #131 (`b32d0f2`) bringt
  die Observed-Drift-Klausel in `knowledge-persistence` + `AGENTS.global.md`.
  Dabei `codebase-audit` gequotet — sein `description` war ungültiges YAML
  (unquoted `": "`), was kein Test prüfte; der YAML-Sweep der Batch-Specs
  hat es aufgedeckt.
- Claude-Ära-Frontmatter repariert (`47fd1f9`): `disable-model-invocation` in
  `handoff`, `wait-what`, `protokoll` und `to-questionnaire` auf
  `metadata.opencode/autoinvoke: false` umgestellt (die Skills waren trotz
  user-invoked-Absicht dem Modell angeboten), `argument-hint` entfernt,
  `HIDDEN_SKILLS` erweitert und ein Guard
  (`test_no_claude_era_inert_fields`) gegen den Rückfall ergänzt.
- think: Orphan/TUI bereinigt (`ff710e4`), OOM-Ursache vom 2026-11-08 bleibt
  bewusst unverfolgt (Entscheid des Nutzers 2026-11-11).
- Quiz-Begründungen inhaltlich gegengelesen (2026-11-11, Folgearbeit zu #94):
  53 Dateien, 1784 Optionen in vier Repos. 55 Begründungen korrigiert
  (falsche Zahlen, vertauschte Zeilen, Begründungen zu Nachbaroptionen,
  erfundene Mechanismen), 21 ASCII-Anführungszeichen in `data-grund`-Werten
  repariert (Attribut endete vorzeitig) und eine „Richtig"-Option ohne
  `data-richtig` ergänzt. Commits: GRG-PMM `6c233ee` (#48), GRG-WMC `a1da493`
  (#12), GRG-INFI `5274752` (#21), GRG-SWP `5e3e274` (#15) — alle vier Issues
  mit Befund-Kommentar geschlossen. Offen bleibt **GRG-PMM#49**: vermutlich
  falscher Antwortschlüssel `KM7-03/q10` (`power.t.test` läuft fehlerfrei, weil
  genau `n` fehlt), drei Fragen mit „wähle die wahre Aussage" ohne richtige
  Option (Legend ergänzen oder fünfte Option) und zwei Prosa-Widersprüche
  (`KM7-02` Yates vs. Freiheitsgrade, `KM7-01` 37+39−2 statt 37+40−2).

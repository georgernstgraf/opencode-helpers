# Persistence Log

## 2026-12-30
* **Update**: #184 wave 2 review fixes (`24d27f9`): DECISIONS #184 entry updated, ARCHITECTURE rows for labeler/script/two test files/three skills and STATE #184 paragraph refreshed; new bullet in DECISIONS on permission matching (whole-command match, `*` only wildcard, last matching rule wins — no leading `*` before an agent-writable path). Labeler permission now three anchored `sync *` rules (a `/tmp` script, `set`, `show` and repository-wide `sync` denied); `issue-status.py sync <N>` single-issue catch-up, non-object JSON exits 4 without traceback; triage/labeler/orchestration point at `issue-workflow` "Ticket Status" and name runnable commands; verdict take-back removes the verdict label first; guard tests cover a failing sync. Verification: 316 tests + `bash -n` + `okf-check` green; live `show` 9 open / 0 would move, `sync --dry-run` and `sync 129 --dry-run` nothing to move, nothing written.
* **Update**: #184 GitHub-Ticket-Status als zweite Achse (`4667f24`): 1 Eintrag in [DECISIONS.md](DECISIONS.md); Guard-/Automations-Abschnitt, Skript-, Test-, Skill- und Agenten-Zeilen in [ARCHITECTURE.md](ARCHITECTURE.md), 1 Bullet (eine Quelle, ein Schreiber) in [CONVENTIONS.md](CONVENTIONS.md); [STATE.md](STATE.md) auf **implementiert, Orchestrator-Sync + Close offen**. Neu: `skills/issue-workflow/scripts/issue-status.py` (`show`/`set`/`sync`), `tests/test_issue_status.py`, Guard-Sync vor den Klon-Checks. Verifikation: 307 Tests + `okf-check` grün; `sync --dry-run` auf `polished-recognition` 5 WOULD SET, nichts geschrieben.
* **Update**: #183 GLM-/DeepSeek-Agenten auf `#high` (`d687404`): 1 Eintrag in [DECISIONS.md](DECISIONS.md); Agenten-/Fleet-Pins, Guard-Default und Doku in [ARCHITECTURE.md](ARCHITECTURE.md) (im Code-Commit) nachgezogen; [STATE.md](STATE.md) auf **closing**. Verifikation: 280 Tests + `okf-check` grün.
* **Update**: #182 Nachtrag `init`-Hinweis (`f7f041b`; Wissen `a7e4d4a`): [STATE.md](STATE.md) auf **closing** (kein offener Punkt mehr); HANDOFF-Task 16 erledigt und nach [HISTORY.md](HISTORY.md) verschoben (1 Eintrag); #182-Eintrag in [DECISIONS.md](DECISIONS.md) um die Init-Hinweis-Entscheidung ergänzt (das Skript nennt den Triage-Check, führt ihn nicht aus) und auf closing gestellt; 1 Fallstrick (Skript-Edits warten, solange eine Session eine Pipeline treibt; ein auf den Owner wartender `closing`-State zählt nicht als laufend) in [PITFALLS.md](PITFALLS.md); 1 Klausel (`init` nennt den Triage-Check) in [ARCHITECTURE.md](ARCHITECTURE.md). Verifikation: 280 Tests + `okf-check` grün.
* **Update**: #182 `/issue` per Nummer oder Beschreibung, Command ohne Skill-Regel, `$HOME` im STATE-Snippet (`be6b77a`): 1 Eintrag in [DECISIONS.md](DECISIONS.md); neuer Abschnitt mit 2 Fallstricken (`~` in gequoteter Zuweisung; Restatement-Drift bei einem Guard, der nur eine Datei pinnt) in [PITFALLS.md](PITFALLS.md); `/issue`-Zeile, `issue-pipeline`-Aufrufspalte, Command-Absatz und zwei Test-Zeilen in [ARCHITECTURE.md](ARCHITECTURE.md); 1 Bullet (Command = Argument-Schicht plus Zeiger) in [CONVENTIONS.md](CONVENTIONS.md); [STATE.md](STATE.md) auf **implemented, not closing**; neuer Task 16 (`init`-Hinweis, Trigger: keine laufende Pipeline auf dem Host) in [HANDOFF.md](HANDOFF.md). Verifikation: 280 Tests + `okf-check` grün.
* **Update**: #181 Flotten-Config `fleet.jsonc` + Symlink-Cutover (`eeb8f08`): 1 Eintrag in [DECISIONS.md](DECISIONS.md); [STATE.md](STATE.md) auf **rollout done, dell/swift open**; HANDOFF-Task 1 (dell) um `link.sh` ergänzt, Swift-Task neu; Cutover live auf elite/think/claw/gregor/kik verifiziert.

## 2026-12-29
* **Update**: #180 Triage-Auswahl Meilenstein-frei/label-frei + Guard-Skip (`a6f56c6`, `64e2012`, `a3d308d`): 1 Eintrag in [DECISIONS.md](DECISIONS.md); Agenten-/Skill-/Test-/Script-/Automations-Zeilen und Automations-Abschnitt in [ARCHITECTURE.md](ARCHITECTURE.md) (im Code-Commit); [STATE.md](STATE.md) auf **closing**. Neu: Guard `scripts/issue-triage-guard.sh` (Baseline fetch/porcelain/rev-list vor dem Dispatch), Timer auf think umgestellt (neu `aut_2c393621a0011XGh4o8tVggYTq`, Shell-Aktion mit Eltern-Session `ses_d3c6cd484ffeYE9FT8e3M2rDYM`; alt `aut_2af0cb3b6001zgI7GK6SWR567j` gelöscht). Verifikation: 19 Triage-Tests + Gesamt-Suite 267 grün; Smoke-Run des neuen Eintrags endete korrekt „Nichts zu tun“ (neuer Filter greift, Rückweg geprüft).

## 2026-12-25
* **Update**: #336 Täglicher Issue-Triage-Lauf (`71e5fe6`, `3134be5`, `7880b38`): neuer Skill `issue-triage`, Agent `issue-labeler`, Test-Guard `tests/test_issue_triage.py`; 1 Eintrag in [DECISIONS.md](DECISIONS.md), Agenten-/Skill-/Test-Tabelle + Automation-Abschnitt in [ARCHITECTURE.md](ARCHITECTURE.md), HANDOFF-Tasks 13/14 in [HANDOFF.md](HANDOFF.md), [STATE.md](STATE.md) auf **closing**; Labels/Automation nur für `polished-recognition` (`aut_2af0cb3b6001zgI7GK6SWR567j`, täglich 04:00 Europe/Vienna), keine für `opencode-helpers`; Verifikation 258 Tests + `okf-check` grün.

## 2026-12-22
* **Update**: #178 Nachtrag Skill `lernplattform` (`5e7fe04`): rollout status "ausgerollt", Landing verification clicks `#site-nav-toggle`, overflow expectation `scrollWidth <= clientWidth`, two new Fallstricke (single-panel landing null guard; scrollbar measurement); updated [STATE.md](STATE.md) (#178 still **closing**).
* **Update**: #178 Neuer Skill `lernplattform` (`a0e56f3`): Added 1 entry to [DECISIONS.md](DECISIONS.md), a Skill row to [ARCHITECTURE.md](ARCHITECTURE.md), a Single-Source bullet to [CONVENTIONS.md](CONVENTIONS.md), and moved [STATE.md](STATE.md) to **closing**; `create-lesson` and README DE/EN link the new skill.

## 2026-12-19
* **Update**: #176 Reviewer-Kontext: Added 1 entry to [DECISIONS.md](DECISIONS.md) (Lesedisziplin, Delta-Briefs, frisches Plan-Review), [ARCHITECTURE.md](ARCHITECTURE.md) issue-pipeline/tests rows, [STATE.md](STATE.md) to **closing**; code commit `2c69c82` (Reviewer-Agent, Skill, `ReviewerHygieneTest`).

## 2026-12-18
* **Update**: #147 Migration auf `/tmp/opencode-<username>/` (`00658e9`): 5 Skills + `PITFALLS.md` migriert, Übergangssatz in `AGENTS.global.md` entfernt, Guard `tests/test_tmpdir_paths.py`; [HANDOFF.md](HANDOFF.md) Task 8 erledigt und Folge-Tasks 10/11 (N1/N4), [STATE.md](STATE.md) auf **closing**, [ARCHITECTURE.md](ARCHITECTURE.md) Tests-Tabelle ergänzt, [PITFALLS.md](PITFALLS.md) `generated.at` gebumpt.
* **Update**: #160 Praxisabgabe-Modus: Added 1 entry to [DECISIONS.md](DECISIONS.md) (Praxisabgabe-Modus + Ersatz-Gate `verify-practice-points.py`, Q1–Q5), updated [STATE.md](STATE.md) to **closing**, [DOMAIN.md](DOMAIN.md), [CONVENTIONS.md](CONVENTIONS.md) and [ARCHITECTURE.md](ARCHITECTURE.md); new gate + 27 hermetic tests. Implementation commits `b0643b2`, `4b76d9f`, `fc88802`.
* **Update**: #160 Code-Review-Runde 1: [STATE.md](STATE.md) note for mode-dependent inputs/done-when, Mode-B commit scope (artifacts only) and anonymous non-submitter count in `CLASS.md`; skill `knowledge-assessment` adjusted.

## 2026-12-17
* **Update**: #173 README run (`975fe5c`): Added 1 entry to [DECISIONS.md](DECISIONS.md) (README remains bilingual, inspiration credits, complete feature list, install guide, links on github.io), updated [STATE.md](STATE.md) to **closing**; homepage commit `b22cefd` in `georgernstgraf.github.io`.
* **Update**: Added 1 entry to [DECISIONS.md](DECISIONS.md) (read-only `sessions` MCP + session reuse policy #172), updated [STATE.md](STATE.md) to **closing**, [ARCHITECTURE.md](ARCHITECTURE.md) rows for `session-context`/tests/scripts and `issue-pipeline`; implementation `211f4cc`.

## 2026-12-15
* **Update**: #158 docs run (`b847706`): HANDOFF Task 9 done, DECISIONS entry, STATE/ARCHITECTURE updates — frontmatter `generated.at` nachgezogen (vorher nicht gebumpt).
* **Update**: [PITFALLS.md](PITFALLS.md) — Issue-Pipeline-`tmpdir`-Abschnitt nach [HISTORY.md](HISTORY.md) verschoben (Bug in #158 behoben, `7b3b919`); Einzeiler-Zeiger bleibt; fehlerhafte `generated.at`-Zeichenkette repariert.
* **Update**: [STATE.md](STATE.md) — #158-Eintrag auf **closing** gesetzt (Pre-Close-Muster #157), Doku-Commit `b847706` und Review-/Meta-Befund ergänzt.
* **Meta-Befund**: Die Pipeline für #158 selbst traf den Bug live (fremder State `polished-recognition-290` im geteilten Tmpdir) und lief auf einem Workaround-Verzeichnis; dokumentiert im Issue-Verlauf.

## 2026-12-12
* **Update**: Added 1 entry to [DECISIONS.md](DECISIONS.md) (Supersession-Sweep #154, incl. owner feedback that the pipeline method has markedly improved code quality) and updated the `issue-pipeline` row in [ARCHITECTURE.md](ARCHITECTURE.md) (#154).

## 2026-12-07
* **Update**: Added 1 entry to [DECISIONS.md](DECISIONS.md), 1 entry to [PITFALLS.md](PITFALLS.md) and 1 line to [CONVENTIONS.md](CONVENTIONS.md) (#145).
* **Update**: Added the search-tool precedence entry to [STATE.md](STATE.md) (#145).

## 2026-12-06
* **Creation**: Added the OKF envelope (body unchanged) to [HANDOFF.md](HANDOFF.md), [DECISIONS.md](DECISIONS.md), [ARCHITECTURE.md](ARCHITECTURE.md), [CONVENTIONS.md](CONVENTIONS.md), [PITFALLS.md](PITFALLS.md), [DOMAIN.md](DOMAIN.md) and [HISTORY.md](HISTORY.md); `okf-check --preserve-from` confirmed 1563/1563 non-empty lines preserved.
* **Update**: Added 1 entry to [DECISIONS.md](DECISIONS.md) and 2 entries to [PITFALLS.md](PITFALLS.md) (#143).
* **Update**: Replaced 4 illustrative `./X.md` links that `okf-check` reported as broken with plain text in [ARCHITECTURE.md](ARCHITECTURE.md), [CONVENTIONS.md](CONVENTIONS.md) and [PITFALLS.md](PITFALLS.md).
* **Update**: Added 1 entry to [STATE.md](STATE.md).
* **Creation**: Created [index.md](index.md).
* **Update**: Added 1 entry to [CONVENTIONS.md](CONVENTIONS.md) and 1 entry to [STATE.md](STATE.md) (#144, `73dab76`).

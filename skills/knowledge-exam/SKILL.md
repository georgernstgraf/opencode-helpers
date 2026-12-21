---
name: knowledge-exam
description: Generate German knowledge-check exams and solution files from the
  taught material (class Git history + WebUntis Lehrstoff). Use when the user
  says "Wissensüberprüfung erstellen", "Knowledge-Check generieren", "Prüfung
  schreiben", "create the knowledge check", "generate a mini-exam" or "make the
  exam for class X", or asks for exam questions plus solutions from what was
  actually taught. Do not use for grading submissions (knowledge-assessment) or
  for assignments in the class folder (homework), and not for LaTeX-PLFs built
  from a task pool with Gruppen A/B (use plf-bauen).
license: MIT
compatibility: opencode
metadata:
  category: education
  output: exam
---

# Knowledge Exam Skill

## Purpose

This skill creates a German knowledge-check exam for a specific class folder
based on the taught material (class Git history, cohort directories and the
WebUntis Lehrstoff record). Use it when asked to generate a mini-exam from the
material covered in class.

## Output Language: MANDATORY GERMAN

The generated exam and solution files MUST be written in natural German with 
proper UTF-8 umlauts (ä, ö, ü, ß). 
Never use English for the exam questions or solutions.

## Target Repository: the private `-T` exam repo (MANDATORY)

Knowledge-check exam and solution files must be written into the teacher's
**private test/exam repository** — the sibling repo named `<subject>-T`
(e.g. `GRG-PMM-T` for `GRG-PMM`), and **only there**. **Never write them into
the public teaching repo.** After the Quality Gate they are committed and
pushed in that private repo (protocol step 7).

Before generating files:

1. Locate the `-T` repo on disk (typically `~/repos/<owner>/<subject>-T`);
   if it does not exist, stop and ask the user.
2. Verify it is up to date (`git fetch && git status -sb`).
3. Read the target repo's `AGENTS.md` — it defines repo-specific conventions:
   file naming (`knowledge_<klasse>_<date>.md` + `_solutions.md`) and class
   folder layout (flat vs. dated subfolder, cohort suffixes like `4ahwit-x`).
4. **Anrede-Gate (CRITICAL):** read the Anrede exclusively from
   `<subject>-T/<kohorte>/anrede.txt` via
   `~/.opencode/skills/grading-shared/read-anrede.sh` (content `Sie` or `Du`).
   If the file is missing, empty, or invalid: **STOP** before writing anything
   and report the path plus the required content in German. Never derive the
   Anrede from the class name or from `AGENTS.md`.

Additional rules (discovered in practice):

- **Prüfungs-Angaben gehören IMMER ins `-T`-Repo** — Knowledge-Checks, PLFs
  und sonstige Prüfungsangaben, niemals ins öffentliche Teaching-Repo.
  HÜ-/Aufgaben-Dateien (`Aufgabe.md` im Klassenordner) sind *keine*
  Prüfungs-Angaben: sie bleiben im Teaching-Repo, damit Schüler:innen sie
  per Clone erreichen (homework-Workflow).
- **Fehlender Kohorten-Ordner im `-T`-Repo ist normal** bei Semesterstart
  (neues SJ: alte `4aaif/`-artige Ordner liegen noch flach im Root, die
  neuen `3aaif/` etc. existieren noch nicht). In diesem Fall den Ordner
  nach den `-T`-AGENTS.md-Konventionen anlegen — nicht abbrechen.
- **Der Zug ist im Klassennamen kodiert** (`3aaif` vs. `3caif`, bzw.
  `3ahwii`-artige Kürzel) — keine künstlichen Zusatz-Suffixe erfinden
  (`-x`, `-a` o. ä.), außer das `-T`-AGENTS.md verlangt sie explizit
  (z. B. bei mehreren parallelen Gruppen derselben Klasse).
- **Nach der Auswertung dürfen Prüfung + Lösung ins öffentliche
  Teaching-Repo** — die Veröffentlichung ist beabsichtigt (Transparenz für
  Schüler:innen, Nachbereitung). Der Rohbestand mit den Abgaben bleibt im
  `-T`-Repo. `knowledge_*`/`_solutions.md` im öffentlichen Repo sind daher
  kein Leak; der Homework-Lauf meldet und verschiebt sie nicht.
- **Gedruckte PLFs mit Gruppen A/B** entstehen aus dem Aufgabenpool (LaTeX-
  Fragmente, Punktesatz, Lösungsschlüssel) — dafür gilt der Skill `plf-bauen`.

## Inputs

- `class`: target class folder name.
- `fach`: (optional) WebUntis-Fachkürzel für den Lehrstoff-Abgleich, z. B.
  `WMC_1`. Wird es weggelassen, über `wu klasse <KLASSE> --details` auflösen
  (Suche nach dem eigenen Fach); schlägt das fehl, ohne WebUntis weiterarbeiten.
- `weeks`: (optional) Begrenzung der Git-Historie des Kohorten-Ordners als
  Zeitanker (Schritt 3); der Prüf-Umfang kommt primär aus WebUntis-Lehrstoff
  und Kohorten-READMEs.
- `exam-date`: (mandatory) the planned exam date, must be either:
  - An ISO date (YYYY-MM-DD format).
  - The literal `today`.
  - The literal `tomorrow`.
- `mc-count`: (optional) number of multiple-choice questions, default 10.
- `free-count`: (optional) number of free-text questions, default 3.

## Protocol

### 1. Validate Inputs

- **Mandatory exam-date parameter**: If `exam-date` is not provided, abort
  immediately with an error message explaining that this parameter is required.
- Confirm that a folder matching `class` exists in the **target `-T`
  repository** (see "Target Repository" section above), not in the teaching
  repo. If the folder does not exist, it may need to be created there —
  check the repo's AGENTS.md conventions first.
- If the `-T` repo cannot be located, stop and ask the user. If only the
  **class folder** is missing, that is normal at semester start — create it
  (see "Target Repository" above), do not abort.
- **Resolve exam-date to ISO format**:
  - If `exam-date` is an ISO date (YYYY-MM-DD), use it as-is.
  - If `exam-date` is `today`, compute today's ISO date.
  - If `exam-date` is `tomorrow`, compute tomorrow's ISO date.
  - Store this resolved date as `<isodate>` for output filenames.

### 2. Resolve Question Counts

- Default values: 10 multiple-choice questions, 3 free-text questions.
- If `mc-count` is not provided, set `mc-count = 10`.
- If `free-count` is not provided, set `free-count = 3`.
- If neither `mc-count` nor `free-count` was provided by the user:
  - Before generating, ask the user: "Sollen 10 MC-Fragen und 3 Freitext-Fragen generiert werden? (j/n)"
  - If the user confirms, proceed with defaults.
  - If the user declines, ask for specific counts before continuing.
- Do NOT ask for confirmation when at least one count was explicitly provided.

### 3. Stoffbasis: Kohorten-Dir, Lessons & WebUntis-Abgleich

Der Prüf-Umfang ist definiert durch **was tatsächlich unterrichtet wurde** —
nicht durch den Semesterplan. Drei Quellen, in dieser Reihenfolge gewichtet:

1. **WebUntis (Authoritäts-Quelle):** `wu lesson <KLASSE>/<FACH> termine
   --mit-lehrstoff` (z. B. `wu lesson 3AAIF/WMC_1 termine --mit-lehrstoff`)
   liefert alle Termine mit eingetragenem Lehrstoff. Achtung: bei langen
   Listen großzügigen Timeout setzen. Der Lehrstoff **fence**t den Prüf-Umfang:
   Fragen dürfen nichts abdecken, was dort nie aufgetaucht ist (z. B. Formulare
   in 3caif ja, in 3aaif nein — Stoffstand strikt kohorenscharf).
2. **Kohorten-Dir im Teaching-Repo:** datierte Tagesordner
   (`YYYY-MM-DD[_]thema/`) mit READMEs, Lesson-Dateien, Demos und
   Aufgabe-Dateien. Die READMEs spiegeln den realen Stoffstand inkl.
   Abgaben und Ausnahmen.
3. **Referenzierte Materialien:** Prepared Lessons (`unterricht/<PREFIX>-NN-*`),
   Beispielprojekte und Unterlagen, soweit sie von den Kohorten-READMEs
   verlinkt sind — dort steht die Stofftiefe für Detailfragen.

Ergänzend: Git-Historie des Kohorten-Ordners als Zeitanker
(`git log --since=<start> -- <kohorte>`), um den unterrichteten Zeitraum
abzugrenzen. Minimal-Commits sind Stunden-Anker, keine vollständige Abdeckung.

- Taucht bei erledigten Terminen **kein Lehrstoff** auf (Status „offen"),
  dem User melden; `wu lesson … lehrstoff eintragen` nur auf expliziten
  Wunsch (Text via `--text-datei` wegen Umlauten, beide parallelen
  Termin-IDs je Datum beschreiben, vorher `--testlauf`).
- **Mehrere Kohorten gleichzeitig?** Pro Kohorte einen eigenen Subagenten
  mit identischem Format-Spec spawnen (parallel) und danach zentral
  gegenlesen.

### 4. Generate Exam Files

- Create `knowledge_<class>_<isodate>.md` inside the class folder.
- Include exactly `mc-count` multiple-choice questions.
- Each multiple-choice question must have exactly 4 answer options, formatted
  as bracket lines (see "Answer-option format" below).
- Each multiple-choice question is worth 4 points total.
- Make the questions as unambiguous as possible, put enough context in.
- Score multiple-choice questions per statement with a penalty: **+1 point**
  for each correctly handled statement (true statement checked, false statement
  left blank) and **−1 point** for each wrongly handled statement (true
  statement left blank, false statement checked); clamp each question to
  **0–4 points** (a question cannot go negative). A `[-]` mark counts 0 for
  that statement (neither +1 nor −1). This is the mandatory default: the old
  +1-only model was unfair because with an even split of true and false
  statements, marking any arbitrary half yielded ~50 % of the points.
- State the scoring rule in the exam header so students know that wrong
  handling costs a point and a question cannot go below 0.
- For every multiple-choice question, explicitly allow students to mark `[-]`
  and briefly explain why they consider the answer ambiguous or
  context-dependent.
- Include exactly `free-count` free-form questions.
- Each free-form question is worth 15 points.
- Put a friendly "Gutes Gelingen" footer at the bottom.

#### Answer-option format (CRITICAL — the exam must be answerable by editing)

Every MC option is an **editable checkbox line**, not a lettered text block.
The student answers by replacing the empty bracket; anything that interrupts
that replacement is a defect:

- Option line: `[ ] <Aussage>` — exactly `[ ]`, one space, then the statement.
- **No letters** (`a)`, `b)`, `A)`, `1.`), **no bullets** (`-`, `*`), **no
  Markdown task-list syntax** (`- [ ]`), **no indentation**.
- **One statement = one physical line.** Never wrap a long statement: break
  points ruin the replacement and the machine-readable answer. Long lines are
  explicitly fine.
- Exactly 4 such lines per MC question, contiguous (no blank lines between
  them), directly under the question stem.
- 1–3 of the 4 statements are true; vary the count from question to question.

```markdown
### 1. Polymarket: der Weg über die CDN

Welche Aussagen über den Angriff auf Polymarket sind richtig?

[ ] Die Angreifer übernahmen eine CDN und lieferten statt des erwarteten ein bösartiges Skript aus.
[ ] Das Skript entzog Guthaben von Wallets, sobald eine Seite aufgerufen wurde.
[ ] Das Skript wurde ungeprüft von einer fremden Quelle geladen, ohne fixierte Version.
[ ] Der Einstiegspunkt lag im eigenen Git-Repository von Polymarket.
```

#### Mandatory "Hinweise" block (verbatim wording, adapted only for Du/Sie)

The hint block must teach the bracket mechanic — without it the students
answer with letters out of habit:

```markdown
- Bei jeder Aussage steht eine leere Klammer `[ ]`. Ersetze sie durch `[x]`,
  wenn die Aussage zutrifft. Lass sie leer, wenn sie nicht zutrifft.
- Hältst du eine Aussage für mehrdeutig, schreibe `[-]` und begründe das in
  einem Satz unter der Frage. Eine so markierte Aussage zählt 0 Punkte.
- Pro Frage können mehrere Aussagen zutreffen. Für jede richtig behandelte
  Aussage gibt es 1 Punkt (zutreffend angekreuzt bzw. nicht zutreffend leer
  gelassen), für jede falsch behandelte Aussage 1 Punkt Abzug (zutreffend
  leer gelassen bzw. nicht zutreffend angekreuzt). Pro Frage sind mindestens
  0 und höchstens 4 Punkte möglich. Raten zahlt sich also nicht aus.
- Erlaubte Hilfsmittel: keine.
```

For `Sie`-classes, switch to the formal form (`Ersetzen Sie …`, `Halten Sie …`).

### 5. Generate Solution File

- Create `knowledge_<class>_<isodate>_solutions.md` in the same folder.
- Keep the student-facing exam and the solution file separate.
- Do not include the solutions in the student-facing exam file.
- Start the solution file with a short `Wertung` block that spells out the
  exact scoring rule (+1/−1 per statement, per-question 0–4, `[-]` = 0) and
  the total points, matching the exam header.
- Solution layout per MC question — **same number and same title as in the
  exam**, then only two things:
  1. one header line `Richtig: ☑ ☑ ☐ ☑` with exactly 4 marks, in the order of
     the exam's statements;
  2. a numbered list `1.`–`4.` with **one short reason per position**, each
     line starting with the same mark (`1. ☑ – …`).
- The statements are **not** repeated in the solution file. The mapping
  position → statement is purely ordinal, so header line and position list must
  match exactly (same count, same order, same mark), and every reason must
  paraphrase its statement closely enough to identify the position without
  looking it up.
- The solution file is teacher-facing: kein Schüler-Footer (Name/Datum-Felder,
  „Gutes Gelingen") am Ende.
- Solution layout per free-form question: Musterlösung + Wertungs-Skizze,
  deren Teilschritte **exakt** auf die Frage-Punkte (Standard 15 P) summieren.

```markdown
### 1. Polymarket: der Weg über die CDN

Richtig: ☑ ☑ ☑ ☐

1. ☑ – Die CDN lieferte statt des erwarteten ein bösartiges Skript aus.
2. ☑ – Beim Aufruf der Seite wurden Guthaben aus den Wallets abgezogen.
3. ☑ – Geladen wurde ungeprüft und ohne fixierte Version.
4. ☐ – Der Einstieg lag gerade nicht im eigenen Git-Repository.
```

### 6. Quality Gate (vor der Übergabe, Pflicht)

Vor der Ablieferung beide Dateien systematisch prüfen — jedes dieser
Kriterien ist in der Praxis schon verletzt worden:

- **Format (vor allem anderen, maschinell):**
  `[check-exam-format.sh](./scripts/check-exam-format.sh) <exam.md>`
  muss ohne Fehler durchlaufen. Es erzwingt je MC-Frage genau vier Zeilen
  `[ ] <Aussage>`, keine Buchstaben-Labels (`a)`, `b)`), keine
  Aufzählungszeichen (`- [ ]`), keine eingerückten Fortsetzungszeilen und den
  Hinweisblock mit `[x]`/`[-]`. Bei Verstoß die Frage neu schreiben, nicht den
  Prüfer umgehen.
- **Rater-Sicherheit:** Die erste Aussage einer Frage darf nicht (fast) immer
  richtig sein. Bei erkennbaren Mustern rotieren: wahre Aussage mit einer
  falschen Position tauschen (Text wandert, Lösungsmarkierung wandert mit).
  Faustregel: blindes Ankreuzen (alles `[x]`, alles leer, „immer die ersten
  zwei/drei", beliebige Hälfte) darf im Erwartungswert nicht mehr als ~30 %
  der MC-Punkte bringen. Falsche Aussagen über die vier Positionen verteilen,
  nicht geballt auf die letzte. Die Anzahl richtiger Aussagen je Frage mischen
  (1–3), sodass über alle Fragen etwa die Hälfte der Aussagen wahr ist — bei
  deutlicher Schieflage bringt „alles leer" oder „alles ankreuzen" fast 50 %.
- **Wertung:** MC = 4 P (je Aussage +1/−1, Frage-Minimum 0); Summen der
  Freitext-Wertungs-Skizzen = Frage-Punkte; Gesamtpunkte in Header und Footer
  identisch.
- **Konsistenz Exam↔Solutions:** Fragennummerierung, Titel und Reihenfolge
  deckungsgleich; Kopfzeile `Richtig: …` und Positionsliste stimmen in Anzahl,
  Reihenfolge und Marke exakt überein (die Aussagen werden in der Lösung nicht
  wiederholt — eine verschobene Position ist ohne Abzählen unsichtbar, also
  Position für Position gegen die Angabe prüfen).
- **Keine Duplikate:** derselbe Fakt (oder dieselbe Rechnung mit denselben
  Zahlen) nicht doppelt prüfen — weder MC↔MC noch MC↔Freitext.
- **Sprache:** durchgehend Du/Sie laut Anrede-Gate (`anrede.txt`), echte Umlaute,
  kein Englisch in Fragen; Fachbegriffe nur, wenn sie unterrichtet wurden
  (z. B. einen unbehandelten Spec-Term vermeiden und das Verhalten stattdessen
  als beobachtbares Ergebnis abfragen).

### 7. Commit im `-T`-Repo (Pflicht)

Nach bestandenem Quality Gate werden **beide** Dateien (Angabe und Lösungen)
im privaten `-T`-Repo committet und gepusht:

- nur der aktuelle Branch, kein Branch-Wechsel, keine PRs;
- Commit-Message auf Deutsch, mit Issue-Nummer nach der Konvention des
  `-T`-AGENTS.md (`Thema: Beschreibung (#N)`); ist keine Nummer bekannt, beim
  Nutzer nachfragen statt raten;
- nur die neuen Prüfungsdateien stagen — fremde, unfertige Änderungen im
  Arbeitsverzeichnis nicht mitnehmen;
- vor dem Push `git fetch && git status -sb` prüfen und ggf. rebasen.

Das `-T`-Repo ist privat; ein Push vor dem Prüfungstermin ist deshalb
zulässig. Vor der Auswertung gelangt eine Prüfung **nie** ins öffentliche
Teaching-Repo; nach der Auswertung ist die Veröffentlichung von Prüfung und
Lösung im Teaching-Repo beabsichtigt (der Rohbestand mit den Abgaben bleibt
im `-T`-Repo).

### 8. Constraints

- Generated exam and solution files are created **only** in the private
  `<subject>-T` repo and are committed and pushed there (step 7). Never create
  them in the public teaching repo, never commit them anywhere else.
- Preserve existing files unless the task explicitly requires replacement.
- Write both generated Markdown files in German.
- UTF-8 is explicitly allowed and preferred in generated Markdown files.
- Do not replace German umlauts with transliterations such as `ae`, `oe`, or
  `ue` unless the surrounding source material explicitly requires that form.

## Done when

- [ ] The `-T` repo is located and fetched, its `AGENTS.md` is read, and the
      Anrede comes from `anrede.txt` — or the run stopped with a German report
      before anything was written.
- [ ] `exam-date` is resolved to `<isodate>`, and `mc-count` / `free-count` are
      either supplied by the user or explicitly confirmed.
- [ ] The scope is fenced by the cohort's WebUntis Lehrstoff; terms with no
      Lehrstoff ("offen") are reported.
- [ ] `knowledge_<class>_<isodate>.md` and
      `knowledge_<class>_<isodate>_solutions.md` exist in the cohort folder of
      the `-T` repo, with the required question counts and scoring (MC = 4 P
      via +1/−1 per statement with per-question minimum 0, free-form = 15 P
      with matching totals).
- [ ] The Quality Gate ran and passed: format linter green, no rater pattern,
      exam↔solutions consistent, no duplicate fact, Du/Sie consistent, real
      umlauts.
- [ ] Format: every MC question has exactly four `[ ]`-statement lines (one
      statement per physical line, no letters, no bullets); the solutions file
      carries `Richtig: ☑ …` plus four position reasons per MC question.
- [ ] Both files are committed and pushed in the `-T` repo only, German commit
      message with the issue number; nothing was written to the public teaching
      repo.

## Output Expectations

- Student exam file in German with the required question counts and scoring.
- Separate teacher solution file in German.
- Filenames must include the class name and the exam date in ISO format
  (resolved from the mandatory `exam-date` parameter).

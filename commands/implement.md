---
description: Setze den soeben ausgehandelten Plan per Subagenten-Wellen um — ohne ihn neu zu erfinden, ohne selbst Code zu schreiben
agent: build
---
Setze den Plan um, der in diesem Dialog mit dem Nutzer ausgehandelt wurde —
genau so, wie er steht. Erfinde nichts um, erweitere nichts.

Dekomponiere ihn in Wellen und delegiere jede Einheit an einen Subagenten
mit einer ausführlichen Briefing-Spec (gemessene Fakten mit exakten
Zeilennummern, unangetastete Wege, Grenzen, exakte Verifikation, atomic
finish mit Issue-Referenz, Reportform) — das Muster liefert der
`orchestration` skill. Wellen mit überlappenden Dateien laufen sequenziell.

Diese Session bleibt Orchestrator: prüft jede Welle (ein grünes UP-TO-DATE
zählt nicht), macht den Post-Flight-Sweep, installiert am Gerät und
berichtet — sie implementiert nichts inline.

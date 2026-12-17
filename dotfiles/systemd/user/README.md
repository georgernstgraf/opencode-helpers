# dotfiles/systemd/user/

Kanonische **Vorlagen** für die userbezogenen systemd-Units, die auf jedem
OpenCode-Host laufen.

**Erstinstallation von Hand, danach automatisch:** Die erste Installation je
Host bleibt manuell (Platzhalter ersetzen, `enable-linger`), weil Node-Pfade
und Bot-Namen hostspezifisch sind. Bereits installierte Units hält seither der
versionierte post-pull-Hook des Clones aktuell: `git config core.hooksPath
hooks` einmalig setzen — danach kopiert `hooks/post-merge` (und
`hooks/post-rewrite` nach Rebase/Amend) geänderte Vorlagen nach
`~/.config/systemd/user/`, sichert die Vorgängerversion und ruft einmal
`systemctl --user daemon-reload`. Vorlagen mit Platzhaltern (`<HOST>`,
`<NODE_BIN_DIR>`) werden übersprungen, und **der Unit-Sync startet oder
restartet nichts** — eine geänderte Unit wird erst beim nächsten Restart
wirksam („restart pending"). Seit #168 plant `hooks/post-merge` nach einem
Pull mit Inkommenden zusätzlich den verzögerten Neustart
(`hooks/schedule-restart.sh`) — entkoppelt per `systemd-run`, aber nur auf
Clones mit dem Opt-in-Symlink `.git/opencode`. Notausstieg:
`OC_NO_UNIT_SYNC=1` (Sync) und `OC_NO_SERVICE_RESTART=1` (Restart-Planung).

| Vorlage | Zweck |
|---------|-------|
| `opencode.service` | OpenCode-V2-Background-Service (`opencode serve --service`, gestartet via `opencode service restart`), lauscht nur auf `127.0.0.1`; Passwortschutz über `~/.config/opencode/service.json` |
| `oc-tg-bot.service` | OpenCode-Telegram-Bot (`@grinev/opencode-telegram-bot` via `npx`), ein eigener Telegram-Bot je Host |

## Installation (Kurzfassung)

```sh
# 1. Server
cp dotfiles/systemd/user/opencode.service ~/.config/systemd/user/
# 2. Bot (Platzhalter <HOST>/<NODE_BIN_DIR> vorher ersetzen)
cp dotfiles/systemd/user/oc-tg-bot.service ~/.config/systemd/user/oc-tg-bot-<HOST>.service
# 3. Pflicht auf jedem Host
sudo loginctl enable-linger "$USER"
# 4. Aktivieren
systemctl --user daemon-reload
systemctl --user enable --now opencode.service oc-tg-bot-<HOST>.service
# 5. Künftige Vorlagen-Änderungen automatisch nachziehen (einmalig)
git config core.hooksPath hooks
# 6. Optional: verzögerten Restart nach Push/Pull aktivieren (clone-lokal)
ln -s "$HOME/.opencode/bin/opencode" .git/opencode
```

Schritt 5 und 6 sind **clone-lokaler Zustand** unter `.git/` (nicht
versioniert, weder in git noch im SVN) — nach einem Neuklonen müssen beide
von Hand neu gesetzt werden. Ohne den Symlink aus Schritt 6 bleiben
`hooks/pre-push` und `hooks/post-merge` still inaktiv (gewollt).

- **Aktualisierung statt Neukopie**: ab Schritt 5 hält der post-pull-Hook die
  bereits installierten Units aktuell (siehe oben). Er startet nichts; ein
  `systemctl --user restart opencode.service` bleibt ein bewusster Schritt
  (er beendet die aufrufende Agent-Session).

- **`enable-linger` ist Pflicht**: ohne Lingering startet der User-Manager die
  Units weder nach einem Reboot noch, wenn kein Login offen ist.
- **PATH**: Units (und `systemd-run`-Hilfsskripte) erben den interaktiven
  Shell-PATH **nicht** — `~/.opencode/bin` kommt aus `~/.bashrc`, nicht aus dem
  User-Manager. `opencode`, `npx`, `journalctl` … gehören in Unit-Skripten
  absolut aufgerufen, sonst `command not found` (real passiert 2026-10-17 bei
  der Übergabe des kik-Servers an die Unit).
- **Port**: ohne Pin nutzt V2 den Default `127.0.0.1:49374`; ein Pin geschieht
  host-lokal über `opencode service set hostname|port` (nicht in der Unit).
- **Passwort**: `opencode service get password`. Basic-Auth-Nutzername ist
  `opencode`. Der Wert gehört in die Bot-`.env`, **nie** ins Repo.
- **Reihenfolge bei der Erstinstallation auf einem Host, auf dem schon ein
  ad-hoc-Server läuft**: erst prüfen, wer `127.0.0.1:<port>` hält
  (`ss -ltnp`), dann den ad-hoc-Prozess stoppen und die Unit starten —
  sonst kämpfen beide um den Port. Achtung: Ein ad-hoc-Server bedient ggf. die
  laufende TUI-Session; deren Übergabe bricht diese Session ab.
- `%h` (systemd-Specifier, Home des Users) hält die Server-Vorlage für `georg`
  und `grafg` identisch.
- Verifikation: `systemctl --user is-enabled --is-active opencode.service`,
  `opencode service status`, Journal: `journalctl --user -u oc-tg-bot-<HOST> -f`.

## Bezug zur Shell

`dotfiles/bash_functions.sh` erwartet genau diese Unit-Namen:
`oc-restart` → `systemctl --user restart opencode.service`, `su-*` für die
allgemeine Unit-Steuerung.

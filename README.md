# Sachkundenachweis Hunde Quiz

Private Quiz-App zum Ueben der Fragen fuer den Sachkundenachweis Hunde.

Quelle der Fragen und Loesungen:
[Tierärztekammer Nordrhein - Sachkundebescheinigung LHundG](https://www.tieraerztekammer-nordrhein.de/tierhalter/sachkundebescheinigung-lhundg/),
Fragebogen und Loesungsschablone, gueltig ab 01.01.2025.

## Lokale Nutzung

Direkt im Browser:

```bash
python3 -m http.server 8000
```

Dann oeffnen:

```text
http://localhost:8000/
```

Im selben WLAN:

```text
http://<mac-ip>:8000/
```

## PWA lokal testen

```text
http://localhost:8000/pwa/
```

Auf iPhone/iPad funktioniert Offline-Caching ueber den lokalen WLAN-Link in der Regel nicht, weil der Service Worker HTTPS braucht.

## GitHub Pages

Der Ordner `docs/` enthaelt die PWA-Variante fuer GitHub Pages.

Nach dem Push zu GitHub:

1. Repository auf GitHub oeffnen.
2. `Settings` -> `Pages`.
3. `Build and deployment` -> `Source`: `Deploy from a branch`.
4. Branch `main` und Ordner `/docs` auswaehlen.
5. Speichern.

GitHub Pages veroeffentlicht die App dann unter:

```text
https://<github-user>.github.io/<repository-name>/
```

Auf iPhone/iPad diese HTTPS-URL in Safari oeffnen und ueber Teilen -> `Zum Home-Bildschirm` installieren.

## Daten neu erzeugen

```bash
/Users/matthias/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 scripts/extract_questions.py
/Users/matthias/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 scripts/build_single_file_app.py
```

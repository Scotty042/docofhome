from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.12.2"

assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == VERSION
assert f'"version": "{VERSION}"' in (ROOT / "frontend/package.json").read_text(encoding="utf-8")
assert f'version = "{VERSION}"' in (ROOT / "backend/pyproject.toml").read_text(encoding="utf-8")
assert f'docofhome-shell-{VERSION}' in (ROOT / "frontend/public/service-worker.js").read_text(encoding="utf-8")

source = json.loads((ROOT / "SOURCE_INFO.json").read_text(encoding="utf-8"))
assert source["version"] == VERSION
assert source["base_version"] == "1.12.1"
assert source["alembic_head"] == "0065"
assert source["release_notes"] == "PROJECT_HISTORY.md"

history = (ROOT / "PROJECT_HISTORY.md").read_text(encoding="utf-8")
for marker in (
    "## 1.12.2 – 2026-12-11",
    "Transaktionale SQLite-Migrationen",
    "## 1.12.1 – 2026-12-11",
    "Migration `0065`",
    "Standardzeitraum „Heute“",
    "Unveränderliche Änderungshistorie",
    "Individuelle Wiederholungsintervalle",
    "## 1.11.2 – 2026-11-23",
    "## 1.11.1 – 2026-11-23",
    "## 1.11.0 – 2026-11-17",
    "Monatsexport und Authentik-Vorbereitung",
    "## 1.10.6 – 2026-11-17",
    "Kundengruppen, Sortierung und BCS",
    "## 1.10.5 – 2026-11-17",
    "Eingabefelder nach Ende leeren",
    "## 1.10.4 – 2026-11-16",
    "Parallele Arbeitszeiten erlauben",
    "## 1.10.3 – 2026-11-12",
    "Arbeitsläufe löschen",
    "## 1.10.2 – 2026-11-12",
    "Tagesgruppen und kompakte Tätigkeitseingabe",
    "## 1.10.1 – 2026-11-12",
    "Verlauf, Datumsfilter und manuelle Arbeitsläufe",
    "## 1.10.0 – 2026-11-12",
    "Migration `0062`",
    "Ticketbasierte Zeiterfassung",
    "## 1.9.3 – 2026-10-30",
    "AMS-Lagerrollen und Original-Store-Bilder",
    "## 1.9.2 – 2026-10-30",
    "Kompaktere Oberfläche",
    "## 1.9.1 – 2026-10-30",
    "Neue Oberfläche nach Designvariante 1",
    "## 1.9.0 – 2026-10-29",
    "Migration `0061`",
    "Filament-Sammlung",
    "## 1.8.0 – 2026-10-29",
    "Migration `0060`",
    "Pushover und ntfy",
    "## 1.7.20 – 2026-10-05",
    "Migration `0059`",
    "LEGO-Sammlung",
    "## 1.7.19 – 2026-09-17",
    "Migration `0058`",
    "Docker-Überwachung unterstützt mehrere",
    "## 1.7.18 – 2026-09-08",
    "Migration `0057`",
    '"full_quality_gate_passed": false',
    "## 1.7.17 – 2026-08-31",
    "Lebenslauf",
    "Paperless-ngx",
    "Migration `0056`",
    "work_item_event_paperless_links",
    "automatische Zuordnung ist bewusst nicht",
):
    assert marker in history, marker

for pattern in (
    "CHANGELOG.md",
    "RELEASE_NOTES_*.md",
    "IMPLEMENTATION_SUMMARY_*.md",
    "RELEASE_MANIFEST_*.json",
    "VALIDATION_*.md",
):
    assert not list(ROOT.glob(pattern)), f"Historische Einzeldateien gefunden: {pattern}"

maintenance = (ROOT / "frontend/src/pages/MaintenancePage.vue").read_text(encoding="utf-8")
for marker in (
    "Zeitstrahl & Profil",
    "Fahrzeugart (PKW, Motorrad …)",
    "Paperless-Dokument verknüpfen",
    "TÜV",
    "Schornsteinfeger",
):
    assert marker in maintenance, marker

paperless = (ROOT / "backend/app/connectors/paperless.py").read_text(encoding="utf-8")
for marker in ('Authorization', 'Token {self.token}', '/api/documents/', 'params["text"]'):
    assert marker in paperless, marker

work_service = (ROOT / "backend/app/services/work.py").read_text(encoding="utf-8")
for marker in ("def subject_timeline", "paperless_links", "activity_kind"):
    assert marker in work_service, marker

# Keep 1.7.14 contracts that remain part of the release.
workloads = (ROOT / "frontend/src/pages/WorkloadsPage.vue").read_text(encoding="utf-8")
for marker in (
    "Docker-Hosts",
    "Server-Schlüssel abrufen",
    "Public Key für authorized_keys",
    "Aktualisierungsintervall",
    "Docker-Socket",
    "Letzter Erfolg",
):
    assert marker in workloads, marker
network = (ROOT / "frontend/src/pages/NetworkPage.vue").read_text(encoding="utf-8")
for marker in ("sortIpTable('device')", "sortIpTable('documented')", "ipSortIcon"):
    assert marker in network, marker

print(f"Releasevertrag {VERSION} geprüft.")

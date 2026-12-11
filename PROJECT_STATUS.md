# DocOfHome – Projektstatus

Stand: 11. Dezember 2026  
Release: **1.12.2**  
Alembic-Head: **`0065`**

DocOfHome ist als selbst gehostete Hausdokumentation mit den Bereichen Assets, Elektro, Netzwerk, Verbrauch, Wartung, Kochbuch, Bilder, Dokumente und Dienste/Container aufgebaut. Die Module sind separat aktivierbar. Aktivierte Module bleiben in der gruppierten Navigation erreichbar; die Hauptmenü-Auswahl steuert den Schnellzugriff.

## Aktueller technischer Stand

- Stabilitätsrelease 1.12.2: transaktionale historische SQLite-Migrationen mit Integritätsprüfung, konsistente ORM-Metadaten und robuste FRITZ!Box-IP-Übernahme; bestehende Validierungen bleiben erhalten.
- Zeiterfassung startet im Zeitraum Heute und gruppiert den Verlauf standardmäßig nach Kunde; Arbeitslaufdialoge sind kompakt und intern scrollbar.
- Wartungs-, Aufgaben- und Historiendialoge sind zentriert, responsiv begrenzt und scrollen lange Inhalte innerhalb des Dialogs.
- Aufgaben, Wartungen und Termine unterstützen individuelle Wiederholungen in Tagen, Wochen, Monaten oder Jahren sowie die Berechnung ab Durchführung oder geplantem Termin. Migration `0065` erhält bestehende Pläne und Historien.
- Globale, unveränderliche Änderungshistorie mit Vorher-/Nachher-Werten, redigierten Zugangsdaten, Akteur/Quelle, erweiterten Filtern und erfassten MCP-Schreibzugriffen. Frühere fehlende Ereignisse werden nicht nachträglich erfunden.

- Filament-Regalplan für R2–R4 mit 120 Plätzen, Lagerhinweis-Suche für beide Formate, optionalem Hex-Code und Mehrfarbig-Markierung. Migration `0064`.
- Grün und Blau stehen jeweils in einem hellen und dunklen Design zur Auswahl.

- Monatlicher CSV-Export mit eigenem Schalter, lokal und optional Nextcloud; Status, Downloads, Wiederholung und Backup/Wiederherstellung der Exporte.
- Gruppierung nach Kunde als standardmäßig aktivierte Checkbox, gemeinsame Tabellenüberschriften einmal je Tag.
- Optionale separate Compose-/SWAG-/Authentik-Vorlagen vorbereitet; keine automatische Freigabe und kein Authentik-Dienst installiert.

- Zeiterfassung mit Sortierung innerhalb der Tagesgruppen, optionaler Kundengruppierung mit Kundensummen, Kundenname in den Tätigkeitssummen und gespeicherter BCS-Markierung. Migration `0063`.

- Nach erfolgreich gespeichertem Ende werden die drei Eingabefelder für die nächste Tätigkeit geleert. Pause und fehlgeschlagenes Speichern erhalten die Eingaben.

- Parallele Tätigkeiten können bei manuellen Arbeitsläufen und nachträglichen Zeitänderungen überlappen. Tätigkeitsdauern werden einzeln summiert.

- Arbeitsläufe über Löschen mit Bestätigungsdialog entfernen; laufende Timer geschützt, Summen und Wiederaufnahme aktualisiert. MCP-Löschen erfordert admin.

- Zeiterfassungsverlauf mit Datumsüberschriften und Tagessummen; Tätigkeit/Ticketnr und Kunde nebeneinander; Wiederaufnahme nur für Tätigkeiten mit Arbeitszeit heute.

- Verlauf der Zeiterfassung mit Standard Heute, Schnellauswahl und Von/Bis; manuelle Arbeitsläufe und nachträgliche Änderungen mit erlaubten Überschneidungen.

- Ticketbasierte Zeiterfassung mit einzelnen Arbeitsläufen, Start/Pause/Ende, Wiederaufnahme, Ticket- und Tagessummen; zehn MCP-Werkzeuge und Datenexport. Migration `0062`.

- AMS-Karten mit Lagerrollendetails; gemeinsamer Abruf eindeutig passender Bambu-Originalbilder für Rollen ohne Bild;

- kompakte Darstellung mit kleineren Titeln, kürzeren Tabellenzeilen und reduzierten Abständen;
- responsives Salbei-Design mit neuer Navigation, Dashboard, Inventarliste und gegliederten Gerätedetails;

- Filament-Sammlung für beliebige Hersteller mit optionaler direkter Bambu-Cloud-/AMS-Anbindung, lokalem Archiv, Nachkaufliste, Bildern und 40 × 30 mm QR-Etiketten;
- insgesamt 59 MCP-Werkzeuge, davon acht für Filament; Lese-, Schreib- und Vollzugriff weiterhin getrennt;

- optionale tägliche Push-Erinnerungen über Pushover und ntfy mit Testversand, Kategorien und dauerhaftem Versandstatus;

- LEGO-Sammlung mit Bilddashboard, Kaufkosten/Teilezahlen, manueller Bearbeitung, Modellmaßen und fünf MCP-Werkzeugen;

- zentrale Versions- und Implementierungshistorie in `PROJECT_HISTORY.md`;
- FastAPI/SQLModel/Alembic-Backend und Vue/Vuetify-Frontend;
- FRITZ!Box-Abgleich über normalisierte MAC-Adressen;
- Docker-Engine-Synchronisierung für Container auf einem konfigurierten Host-Asset;
- optionale Integrationen für Home Assistant, Immich, Nextcloud und Paperless-ngx;
- Bezugsobjekt-Profile und objektübergreifender Lebenslauf für Wartungen, Prüfungen, Messungen und Termine;
- manuelle Paperless-Verknüpfungen an Wartungs-/Historieneinträgen ohne PDF-Duplikate;
- MCP-Endpunkt für berechtigten Lese-/Schreibzugriff;
- mehrere Docker-Hosts per fest gepinnter SSH-Public-Key-Verbindung oder lokalem Socket;
- persistente Daten unter `/data` und migrationsgestützte Updates.

Vor jedem Update ist ein vollständiges Backup des persistenten `data`-Ordners empfohlen. Release-spezifische Details und frühere technische Entscheidungen stehen ausschließlich in `PROJECT_HISTORY.md`.

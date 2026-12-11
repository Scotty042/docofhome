# DocOfHome MCP einrichten (Verweis)

## Ergänzungen in 1.7.18

Die Rezeptsuche akzeptiert `offset` (ab 0) und `limit` (1 bis 100, Standard 100).
Neben `items` und `count` werden `total`, `has_more` und `next_offset` geliefert.
Solange `has_more` wahr ist, mit `offset=next_offset` und identischen Filtern
weiterlesen. Eine erste Seite allein ist keine vollständige Dublettenprüfung.
Bei parallel geändertem Bestand kann eine Offset-Suche Einträge verschieben;
Bestandsprüfungen bei Bedarf wiederholen. Es wird keine automatische Dublette gelöscht.

MCP-Änderungen von Bezugsobjekten erhalten das vorhandene `profile`, Änderungen
von Tätigkeiten erhalten `activity_kind`. `create_activity` nimmt zusätzlich die
Tätigkeitsart entgegen. Vorhandene Werkzeuge und Berechtigungsstufen bleiben erhalten.

Ab 1.12.1 unterstützen `create_activity` und `update_activity` individuelle
Wiederholungen: `recurrence_every` (Anzahl), `recurrence_unit` (`days`, `weeks`,
`months`, `years` oder `none`) und `recurrence_basis` (`completion` für tatsächliche
Durchführung, `scheduled` für den geplanten Termin). `create_activity` nimmt außerdem
`item_type` (`maintenance` oder `task`) entgegen. Nicht übergebene Werte bleiben beim
Bearbeiten erhalten; `recurrence_unit=none` macht den Eintrag einmalig. Die
Durchführungshistorie bleibt erhalten. `log_activity` setzt bei offenen wiederkehrenden
Einträgen den Folgetermin; `add_history_entry` bleibt die reine Nachpflege ohne Änderung
der Fälligkeit. MCP-Schreibvorgänge erscheinen in der globalen Änderungshistorie mit der
Quelle MCP. Zugangstokens und andere Zugangsdaten werden darin nicht gespeichert.

## Einrichtung

Seit 1.7.9 umfasst MCP zusätzlich Kochbuch, Wiki, Notizen, Assets, Orte, Stammdaten,
Verbrauch und Netzwerk. Vor dem Anlegen sollen immer die jeweiligen Suchwerkzeuge verwendet
werden. Lesezugriffe benötigen `read`, Änderungen `write` und Lösch-/Archivieraktionen `admin`.

Clients ohne konfigurierbaren Bearer-Header können denselben Server über
`https://example.test/mcp/<token>` ansprechen. Tokenprüfung und Berechtigungen sind identisch.
Da Token-URLs in Browser-Historien und Proxy-Logs erscheinen können, bleibt
`Authorization: Bearer <token>` die bevorzugte Variante.

Die vollständige und maßgebliche MCP-Anleitung ist seit 1.7.7 in das bestehende
**DocOfHome-Handbuch/Runbook** integriert. In der Anwendung führt der Button
**„MCP-Dokumentation im Handbuch öffnen“** direkt zum Abschnitt „MCP-Zugriff und SWAG“.

Die folgende ältere Kurzfassung bleibt als Kompatibilitätsverweis erhalten.

DocOfHome 1.7.6 enthält den MCP-Server direkt im vorhandenen Backend. Es wird kein
zusätzlicher Docker-Container und kein zusätzlicher veröffentlichter Container-Port benötigt.

## 1. MCP in DocOfHome aktivieren

1. **Einstellungen → Integrationen → ChatGPT / MCP** öffnen.
2. **Token erzeugen** wählen und den angezeigten Token sofort sicher kopieren.
   DocOfHome speichert nur den SHA-256-Hash; der Klartext kann später nicht erneut angezeigt werden.
3. Eine Berechtigungsstufe auswählen:
   - **Nur lesen**: Abfragen ohne Änderungen.
   - **Lesen & Schreiben**: Abfragen, Bezugsobjekte/Tätigkeiten anlegen oder bearbeiten und Durchführungen protokollieren.
   - **Vollzugriff**: zusätzlich Löschoperationen.
4. Optional die öffentliche Adresse eintragen, zum Beispiel
   `https://mcp.example.de/mcp`.
5. **MCP-Zugriff aktivieren** und die Einstellungen speichern.

Der MCP-Endpunkt ist immer exakt `/mcp`. Die normale REST-API bleibt unter `/api/v1`.

## 2. Empfohlene Veröffentlichung über SWAG/nginx

Nach außen sollte ausschließlich der MCP-Endpunkt veröffentlicht werden. Die normale
DocOfHome-Oberfläche, `/api/v1` und `/docs` müssen für ChatGPT nicht erreichbar sein.

Beispiel für einen eigenen MCP-Hostnamen:

```nginx
server {
    listen 443 ssl;
    listen [::]:443 ssl;

    server_name mcp.example.de;

    include /config/nginx/ssl.conf;

    location = /mcp {
        include /config/nginx/proxy.conf;
        proxy_pass http://docofhome:8000/mcp;
    }

    location / {
        return 404;
    }
}
```

`docofhome:8000` muss an den tatsächlichen internen Container-/Servicenamen angepasst
werden. Falls SWAG und DocOfHome nicht im selben Docker-Netz liegen, ist stattdessen ein
von SWAG erreichbares internes Ziel zu verwenden.

Am Router ist dafür kein zusätzlicher DocOfHome-Port erforderlich: Die externe Verbindung
läuft wie andere SWAG-Dienste über HTTPS/443.

## 3. MCP-Client verbinden

Im MCP-Client werden benötigt:

- URL: `https://mcp.example.de/mcp`
- Authentifizierung: Bearer Token
- Token: der einmalig von DocOfHome erzeugte Wert `doh_mcp_...`

Der HTTP-Header lautet technisch:

```text
Authorization: Bearer doh_mcp_...
```

## Sicherheitshinweise

- MCP ist nach einer Neuinstallation standardmäßig deaktiviert.
- Ohne eingerichteten Token lässt sich MCP nicht aktivieren.
- Ein deaktivierter MCP-Endpunkt antwortet mit HTTP 404.
- Ein fehlender oder falscher Token antwortet mit HTTP 401.
- **Token erneuern** invalidiert den bisherigen Token sofort.
- Der Token sollte nicht in Compose-Dateien, Git-Repositories oder öffentlich zugänglichen
  Reverse-Proxy-Konfigurationen hinterlegt werden.
- Für den normalen Einsatz mit ChatGPT ist **Lesen & Schreiben** sinnvoll; Vollzugriff sollte
  nur aktiviert werden, wenn MCP auch löschen dürfen soll.


## Zeiterfassung ab 1.10.0

Nach dem Update die Werkzeugliste im MCP-Client neu laden. Insgesamt 53 Werkzeuge.

| Werkzeug | Berechtigung | Funktion |
| --- | --- | --- |
| `list_work_intervals` | read | Arbeitsläufe, optional Ticketfilter; `offset`, `limit` (1–100), `has_more`/`next_offset` |
| `start_work_interval` | write | Neuer Timeslot mit `ticket`, `customer`, optional `info`; auch Wiederaufnahme |
| `stop_work_interval` | write | Laufenden Timeslot per `interval_id` und `action` (`pause` oder `end`) schließen |
| `get_work_day` | read | `day` als YYYY-MM-DD: Gesamtsumme, Ticketsummen und Timeslots in Installationszeitzone |

Vor Start die aktiven Arbeitsläufe prüfen. Ein neuer Start stoppt niemals einen bestehenden Timer. Wiederaufnahme erzeugt einen neuen Timeslot. Summen werden in Sekunden geliefert. Beide Authentifizierungswege bleiben unterstützt.


### Manuelle Zeiten und Korrekturen ab 1.10.1

`save_work_interval` benötigt write und ergänzt einen abgeschlossenen Arbeitslauf. Mit `interval_id` wird der bestehende Lauf bearbeitet. Pflichtangaben: `ticket`, `customer`, `started_at`, `ended_at`; optional `info`. Zeiten als ISO-8601 mit Zeitzone. Es gelten dieselben Regeln wie in der Oberfläche: Ende nach Anfang, keine Zukunft und keine Änderung laufender Timer. Ab 1.10.4 sind überschneidende Zeiträume für parallele Tätigkeiten erlaubt; ihre Dauer wird je Tätigkeit mitgezählt. Vor Anlegen `list_work_intervals` einschließlich weiterer Seiten nach Dubletten durchsuchen. Insgesamt jetzt **54 Werkzeuge**; Werkzeugliste im Client neu laden.


### Oberflächenbezeichnung ab 1.10.2

Das Feld `ticket` wird in der Oberfläche als **Tätigkeit/Ticketnr** bezeichnet und kann auch eine Tätigkeitsbezeichnung enthalten. MCP-Feldnamen und die 54 Werkzeuge bleiben unverändert. Tagesgruppen und die heutige Wiederaufnahmeliste betreffen die Oberfläche; `list_work_intervals` kann weiterhin frühere Arbeitsläufe lesen.


### Arbeitslauf löschen ab 1.10.3

`delete_work_interval(interval_id)` benötigt **admin** und löscht genau einen abgeschlossenen oder pausierten Arbeitslauf endgültig, einschließlich aller Tagesanteile. read und write reichen nicht aus. Laufende Timer sind geschützt; zuerst pausieren oder beenden. Vorher die konkrete ID und Zeitspanne mit `list_work_intervals` prüfen. Insgesamt **55 Werkzeuge**; Werkzeugliste nach Update neu laden.


### BCS und Kundensummen ab 1.10.6

- `set_work_interval_bcs(interval_id, bcs)` benötigt write. `bcs` ist true oder false. Es ändert nur die Markierung, auch bei aktivem Timer.
- `save_work_interval` unterstützt optional `bcs`. Beim Bearbeiten bleibt ein nicht übergebener Wert erhalten; neue Arbeitsläufe starten mit false.
- Lesewerkzeuge liefern das Feld `bcs`. `get_work_day` liefert je Tätigkeit/Ticketnr **und Kunde** eine Summe mit `customer`, damit identische Ticketnummern verschiedener Kunden nicht verschmelzen.
- Insgesamt **56 Werkzeuge**; nach Update die Werkzeugliste neu laden. Bearer und Tokenpfad bleiben unterstützt. read darf keine BCS-Markierung ändern; Löschen benötigt weiterhin admin.


## Monatliche Exporte und optionale Authentik-Absicherung ab 1.11.0

Zusätzlich `get_time_exports` (read), `configure_time_exports` (write; enabled, upload_to_nextcloud, nextcloud_folder) und `run_time_export` (write). Der Lauf exportiert den Vormonat erneut und nutzt die gespeicherte Upload-Einstellung. Insgesamt **59 Werkzeuge**. Nach Update Werkzeugliste neu laden. Exportanleitung: [TIME_EXPORTS.md](TIME_EXPORTS.md).

Für eine Absicherung der Browseroberfläche mit Authentik bleibt MCP ein eigener Tokenzugang. Die optionale separate SWAG-Vorlage lässt ausschließlich MCP-Pfade passieren und sperrt UI/API-Routen; Downloads erfolgen über die geschützte Browser-Domain. Beide bisherigen MCP-Authentifizierungswege bleiben erhalten. Einrichtung und Abnahmetests: [SWAG_AUTHENTIK.md](SWAG_AUTHENTIK.md).

# Betriebsweg A · Linux, systemd und nginx

**Referenzentwurf für Debian 13, noch keine erprobte Installation.** Die Import-Sandbox braucht bubblewrap und User-Namespaces; die Härtungsoptionen der Units müssen damit noch geprüft werden. Dieser Weg braucht weder Cloudron noch Containerwerkzeuge. Die [gemeinsame Betriebsanleitung](betrieb.md) definiert Release, Einstellungen, Prozesse, Prüfungen und Rückfall. Die folgenden Beispiele zeigen deren Abbildung auf einen einzelnen Linux-Host.

## 1. Host und Release

1. Eigene Domain mit DNS, TLS-Zertifikat und automatischer Erneuerung vorbereiten. Nur den HTTPS-Proxy öffentlich erreichbar machen. Separates, nicht interaktiv nutzbares Dienstkonto `fedistage` einrichten. Installation und Build erfolgen unter einem davon getrennten Konto.
2. Versionsvorgaben des Tags für Python, `uv`, Git und Make erfüllen. Systempakete für nginx, SQLite mit FTS5, Fontconfig, LibreOffice Impress, Poppler und freigegebene Fonts gemäß Release-Liste installieren. Freien Platz und die Isolation der Dokumentprozesse vorab prüfen.
3. Den geprüften Quellstand aus GitHub nach `/opt/fedistage/releases/<tag>/` übernehmen. Dort die gemeinsamen Build-Schritte ausführen. Die virtuelle Umgebung direkt im endgültigen Release-Verzeichnis erzeugen. Das Dienstkonto darf Programm und `.venv` lesen und ausführen, aber nicht ändern.
4. `current` unter `/opt/fedistage/` zeigt auf das aktive Release. Die Konfiguration liegt außerhalb in `/etc/fedistage/app.env`. Die Schlüsseldatei unter `/etc/fedistage/` nur für Administrator und Dienst lesbar halten. Einstellungen und Schlüssel überleben einen Releasewechsel.
5. `/var/lib/fedistage` mit geschütztem Unterverzeichnis `files/` für Präsentationen und `/var/cache/fedistage/work` für Arbeitskopien gehören dem Dienstkonto mit Modus `0700`. Keinen dieser Pfade direkt über nginx ausliefern.

Auszug aus der geplanten Umgebung, ergänzt um die Betreiberangaben gemäß Betriebsanleitung:

```ini
APP_ENV=production
PUBLIC_ORIGIN=https://slides.example.org
STATE_DIR=/var/lib/fedistage
TMPDIR=/var/cache/fedistage/work
ACTION_TOKEN_DIR=/run/fedistage-web
DJANGO_SECRET_KEY_FILE=/etc/fedistage/django.key
TRUSTED_PROXIES=127.0.0.1
```

## 2. Prozesse und HTTPS

Vor dem ersten Start `manage.py check --deploy` und die Migration aus dem Release-Verzeichnis ausführen. Verwaltungsbefehle müssen dieselbe Umgebung und UID wie der Dienst erhalten. Das geht etwa mit einer systemd-Oneshot-Unit mit `EnvironmentFile`, `User` und `WorkingDirectory`. Niemals fremde Konfigurationsdateien als Shellcode ausführen.

Beispiel für `fedistage-web.service`:

```ini
[Unit]
Description=FediStage web
After=network.target

[Service]
User=fedistage
Group=fedistage
WorkingDirectory=/opt/fedistage/current
EnvironmentFile=/etc/fedistage/app.env
RuntimeDirectory=fedistage-web
RuntimeDirectoryMode=0700
ExecStart=/opt/fedistage/current/.venv/bin/gunicorn config.wsgi:application --workers 2 --bind 127.0.0.1:8000
Restart=on-failure
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/var/lib/fedistage /var/cache/fedistage/work
UMask=0077

[Install]
WantedBy=multi-user.target
```

Eine zweite Unit `fedistage-import.service` verwendet als `ExecStart` den Aufruf `/opt/fedistage/current/.venv/bin/python manage.py run_imports`. `RuntimeDirectory` gehört nur zur Web-Unit. Ein Bereinigungskommando mit Timer ist geplant, im MVP aber noch nicht vorhanden. Die Unit-Härtung ersetzt die gesonderte Abschottung der Parser nicht. Vor Aktivierung Units mit `systemd-analyze verify` prüfen, anschließend `daemon-reload`, Dienste und Timer aktivieren und Status sowie Journal prüfen.

Im eigenen HTTPS-VHost von nginx mit gültigem Zertifikat, festem `server_name`, HSTS und separater HTTP-Weiterleitung:

```nginx
client_max_body_size 105m;
location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $server_name;
    proxy_set_header X-Forwarded-Proto https;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_set_header Forwarded "";
    proxy_set_header X-Forwarded-Host "";
}
```

Andere Hostnamen am Default-VHost abweisen. Zugriffsdaten minimieren, insbesondere keine Callback-Querys protokollieren. Mit `nginx -t` prüfen, kontrolliert neu laden. `/health/` von außen auf `200` ohne Redirect testen, dann die gemeinsame Abnahme ausführen.

## 3. Sicherung, Update und Rückfall

- Täglich während einer gemeinsamen Schreibpause SQLite über die Backup-API bzw. `.backup` und `/var/lib/fedistage/files/` sichern. Integrität der Kopie prüfen, Konfiguration und Schlüssel geschützt zuordnen und getrennt vom Host sichern. `/run` und temporäre Arbeitskopien ausschließen. Restore auf isoliertem Host testen.
- Für N+1 neues Verzeichnis neben N bauen. Vor Umschalten Wartungsmodus aktivieren, Timer und Dienste anhalten, Sicherung verifizieren. Migration mit dem Interpreter **des neuen Releases** und den bestehenden Einstellungen ausführen. Erst nach Erfolg `current` durch atomaren Austausch des Symlinks umstellen.
- Dienste starten, Proben aus dem Betriebsvertrag ausführen, Timer und Schreibzugriffe wieder freigeben. Bei Fehler altes Ziel nur mit passendem Schema aktivieren, sonst gemeinsame Wiederherstellung vornehmen. Vorherigen Stand bis zur Abnahme erhalten.
- Lokale Konfiguration gehört außerhalb von Git. Änderungen an der Anwendung als Pull Request zurückgeben, damit zukünftige Versionen ohne lokale Quelltextänderung installierbar bleiben.

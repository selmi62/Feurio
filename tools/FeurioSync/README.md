# FeurioSync für Windows

FeurioSync überwacht die persönliche Feurio-Datei des angemeldeten Benutzers. Es arbeitet unabhängig vom Symcon-Modul. Die Aufgabe synchronisiert ausschliesslich vom PC zum Server.

## Einrichtung

1. ZIP vollständig entpacken. Feurio schliessen. Vor dem ersten Start müssen die lokale Sammlung und die Serverdatei vorhanden sein. Der PC ist die massgebliche Quelle. Bei der ersten Ausführung dient die vorhandene Serverdatei als Vergleichsstand.
2. Die unten angegebenen Pfade prüfen. Bei abweichender Installation die Pfade SOURCE in sync.py und DEST in setup.py vor dem Start anpassen.
3. **Installieren.cmd** im entpackten Ordner als normaler Benutzer starten. Python ab 3.10 mit pythonw.exe und der Befehl python.exe sind erforderlich. Nach der Vorprüfung mit JA bestätigen.
4. Der Installer prüft zuerst die Dateien und registriert die Aufgabe FeurioSync für die Benutzeranmeldung. Sie startet sofort. Nach etwa einer Minute den Eintrag in `%LOCALAPPDATA%\FeurioSync\sync.log` prüfen. Die Aufgabe läuft im Hintergrund, solange der Benutzer angemeldet ist.

| Einstellung | Standard |
| --- | --- |
| Quelle | `%LOCALAPPDATA%\VirtualStore\Program Files (x86)\Feurio\db_personal.cdb` |
| Ziel | `\\server\CDArchiv\db_personal.cdb` |
| Einstellungen | `%LOCALAPPDATA%\FeurioSync\config.json` |
| Sicherungen | Unterordner FeurioSync-Backup neben der jeweiligen Datenbank |

## Verhalten

Nach 30 Sekunden ohne erkannte Inhaltsänderung prüft die Aufgabe CD-Kennungen, Datensatzenden und Titelzahlen. Feurio muss die Daten auf die Festplatte geschrieben haben. Der Abgleich prüft die Dateiattribute alle fünf Sekunden und den Inhalt spätestens nach einer Minute im laufenden Normalbetrieb. Bei Netzwerkfehlern folgen weitere Versuche. Eine geöffnete Symcon-Kachel prüft die Serverdatei in ihrem eigenen Intervall.

Nur neue oder geänderte Felder für Interpret, Album, Titel und Titelinterpret werden formatiert. Der Leser verwendet Windows-1252. Er vereinheitlicht Leerzeichen, Grossbuchstaben am Wortanfang, CD, DJ, AC-DC, Klammern, Schrägstriche, Bindestriche und geläufige Zusätze wie Feat., Live und Radio Edit. Sondernamen und mehrdeutige Titel können falsch interpretiert werden. Persönliche Notizen bleiben unverändert. Gleichlautende CD-Kennungen werden nach Vorkommen zugeordnet.

Der Server bekommt die bereinigte Fassung zuerst. Solange ein Feurio-Prozess läuft, wartet die lokale Korrektur. Nach dem Schliessen müssen beide Dateien noch zum erwarteten Stand passen. Erst dann wird auch die lokale Datenbank gesichert und ersetzt. Beim erneuten Öffnen zeigt Feurio den neuen Stand. Für reine Serverkorrekturen python -B setup.py --server-only ausführen.

Vor dem Austausch wird eine Sicherung angelegt und die neue Datei im Zielordner geprüft. Pro Seite bleiben die letzten fünf eigenen Sicherungen. Frühere manuelle Sicherungen werden nicht gelöscht. Eine fehlende CD-Kennung, eine separat geänderte Serverdatei beim nächsten Abgleich oder eine unvollständige Datei stoppen die Übertragung. FeurioSync synchronisiert keine Löschungen automatisch. Fehler stehen im Protokoll. Der Erstvergleich kann fremde Änderungen vor der Installation nicht erkennen.

## Anhalten und Wiederherstellen

Mit **Entfernen.cmd** die Aufgabe stoppen und aus der Aufgabenplanung entfernen. Die Sicherungen, Programme und das Protokoll bleiben erhalten. Vor dem Wiederherstellen Feurio schliessen, aktuelle Dateien separat sichern und die passende .bak als db_personal.cdb an den gewünschten Ort kopieren. Vor erneuter Einrichtung beide Datenbanken manuell abgleichen. Falls der gespeicherte Vergleichsstand nicht mehr passt, die zugehörige Datei mit 16-stelligem Hex-Namen im Einstellungsordner separat sichern und aus diesem Ordner verschieben.

## Tests

`python -B test_sync.py` testet mit temporären Dateien. Ein optionales Argument mit dem Pfad zu einer CDB prüft zusätzlich, ob eine angehängte Test-CD die bisherigen Daten unverändert lässt. Die angegebene Datei bleibt unangetastet.

# Feurio Touch mit manuellem Import

Diese Version enthält die Symcon-10-Bibliothek HausCDArchiv und den Windows-Helfer FeurioSync. Die Sammlung selbst gehört in eine separate private Sicherung. Auch die Symcon-Konfiguration mit Objektbaum und Raster muss separat gesichert werden.

## Wiederherstellung auf dem Symcon-Server

1. Das [ZIP dieses Zweigs](https://github.com/selmi62/Feurio/archive/refs/heads/touch-manuell.zip) herunterladen und entpacken. Bestehende Moduldateien und beide Datenbanken vor einem Austausch sichern.
2. Eine gültige Kopie von `db_personal.cdb` aus der privaten Sicherung unter `C:\CDArchiv\db_personal.cdb` bereitstellen. Bei einer Erstinstallation kann die Datei bei geschlossenem Feurio vom PC kopiert werden. Eine vorhandene neuere Sammlung zuerst vergleichen. Für Symcon muss die Datei lesbar und der Ordner für die Importaufträge beschreibbar sein.
3. Bei einer lokalen Installation den Ordner `HausCDArchiv` unter dem Symcon-Kernelverzeichnis in `modules` anlegen. Darin müssen direkt `library.json`, `LICENSE` und der Unterordner `Archiv` mit seinen vier Dateien liegen. Keine zusätzliche ZIP-Verzeichnisebene kopieren. Nur eine Kopie der Bibliothek installieren. Über Module Control die Bibliothek HausCDArchiv neu laden, bei Bedarf beim nächsten geplanten Symcon-Start einlesen lassen.
4. Die wiederhergestellte Instanz HausCDArchiv verwenden oder zentral eine Instanz „Feurio Touch · Manueller Import“ anlegen. Vorgaben sind `C:/CDArchiv`, `db_personal.cdb` und `CheckSeconds=0`. Auf der Touch-Seite nur die Instanz verlinken, den Symcon-Titel und den Maximierungspfeil ausblenden. Im Querformat 12 × 6 Rasterfelder verwenden. Die Suche und die Detailansicht funktionieren bereits mit der Serverkopie.

## Feurio-PC

1. Python ab 3.10 mit pythonw.exe und dem Befehl python installieren. Die Aufgabe läuft im Konto des Feurio-Benutzers nach dessen Windows-Anmeldung. PC und Server brauchen übereinstimmende Uhrzeiten.
2. Quelle ist `%LOCALAPPDATA%\VirtualStore\Program Files (x86)\Feurio\db_personal.cdb`. Der Benutzer muss unter `\\server\CDArchiv` auf denselben Serverordner zugreifen und dort Dateien erstellen und ersetzen können. Nur vertrauenswürdigen Konten Zugriff gewähren. Bei abweichendem Servernamen den Zielpfad in Windows/setup.py und Windows/sync.py gleich anpassen.
3. Im entpackten Ordner Windows mit `python -B setup.py --check` die Dateien ohne Installation prüfen. Eine vorhandene Aufgabe FeurioSync zuerst prüfen. Wenn sie bereits den manuellen Helfer ausführt, ist keine Neuinstallation nötig. Bei Ersatz den Ordner `%LOCALAPPDATA%\FeurioSync` und die Aufgabe sichern. Nur bei der eigenen bisherigen Aufgabe Entfernen.cmd verwenden.
4. Installieren.cmd als normaler Benutzer ausführen und nach der Vorprüfung mit JA bestätigen. Die Aufgabe FeurioSync startet sofort. Im Protokoll `%LOCALAPPDATA%\FeurioSync\sync.log` sollte „Manueller Modus“ erscheinen.

## Funktion prüfen

Die CD-Sammlung am Touch öffnen und ins Suchfeld tippen. Die Schweizer QWERTZ-Tastatur unterstützt Umlaute und Sonderzeichen. „Fertig“ schliesst sie. Unter „Filter & Sortierung“ gibt es eine zweite Suche für Extra-Infos. Die Darstellung verwendet keine Cover.

Feurio nach der Eingabe speichern und möglichst schliessen. „Feurio importieren“ sendet einen kurz gültigen Auftrag über FeurioTouch.request. Der Helfer liefert die Antwort in FeurioTouch.status. Bei identischen Dateien erscheint „Bereits aktuell“. Bei ausgeschaltetem PC bleibt der Serverstand verfügbar. Nach der Anmeldung erneut tippen. Es gibt keinen automatischen Datenabgleich.

Der Helfer liest die PC-Datei unverändert, prüft die Datensätze und stoppt bei fehlenden bisherigen CD-Kennungen. Auch Änderungen an vorhandenen CDs werden beim Import übernommen. Vor dem Ersetzen legt er eine Kopie in FeurioSync-Backup auf dem Server an. Bei Bedarf eine geprüfte Sicherung bei gestopptem Helfer als db_personal.cdb wiederherstellen. Den PC-Stand vor dem nächsten Import vergleichen.

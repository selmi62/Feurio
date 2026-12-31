# Feurio für Symcon

Durchsuche deine persönliche Feurio-Datenbank in der Kachelvisualisierung von Symcon 10. Die HTML-SDK-Kachel zeigt CD-Sammlung, Musiktitel, Statistik, Zusatzinfos und optional vorhandene Cover. Sie liest die CDB direkt und schreibt keine Änderungen in die Sammlung.

## Touch-Version mit manuellem Import

Die [Wiederherstellungsanleitung und die Installationsdateien](https://github.com/selmi62/Feurio/tree/touch-manuell#readme) für HausCDArchiv befinden sich im Zweig `touch-manuell`. Diese separate Version enthält eine Schweizer Bildschirmtastatur und den Windows-Helfer für den Import auf Tastendruck. Die persönliche Datenbank muss separat gesichert werden.

## Einrichten

1. Feurio schliessen und **db_personal.cdb** auf den Symcon-Server kopieren. Ein möglicher Quellordner auf Windows ist `%LOCALAPPDATA%\VirtualStore\Program Files (x86)\Feurio`. Die Datei im Installationsverzeichnis kann älter sein.
2. In Symcon über Module Control die Bibliothek `https://github.com/selmi62/Feurio.git` einbinden und eine Instanz **Feurio** anlegen.
3. Im Instanzformular **Ordner durchsuchen** wählen. Ein leeres Ordnerfeld zeigt die Laufwerke des Servers. Einen Unterordner und dann die gewünschte CDB auswählen. Alternativ den Ordner direkt eintragen. Die Auswahl ändert zunächst nur das Formular.
4. Änderungen übernehmen und **Gespeicherte Datenbank prüfen** drücken. Die Prüfung kontrolliert die Lesbarkeit und den Feurio-Listenkopf. Beim Öffnen prüft der Leser die einzelnen Datensätze.
5. Die **Instanz** in der Kachelvisualisierung anzeigen. Für eine kleine Kachel steht die Vollbildansicht zur Verfügung. Eine bestehende Web-Content-Variable kann nach dem Test durch die Instanz ersetzt werden.

| Einstellung | Beispiel |
| --- | --- |
| Titel der Kachel | Mein CD-Archiv |
| Ordner auf dem Server | `C:\CDArchiv\Feurio` |
| Dateiname | `db_personal.cdb` |
| CoverCache (optional) | `C:\CDArchiv\CoverCache` |

Für eine Netzwerkfreigabe den UNC-Ordner eintragen, etwa `\\PC\Musikfreigabe\Feurio`. Massgeblich sind die Leserechte des Symcon-Dienstes. Laufwerksbuchstaben des angemeldeten Desktop-Benutzers können dort fehlen.

## Aktualisieren und Datenschutz

Bei einer Serverkopie nach Änderungen die geschlossene CDB erneut kopieren, möglichst unter einem temporären Namen und erst nach vollständiger Übertragung austauschen. Beim Öffnen liest die Kachel den aktuellen Stand. Die geöffnete Kachel prüft standardmässig alle 60 Sekunden den Dateiinhalt per SHA-256. Dafür liest der Server die Datei pro geöffneter Kachel vollständig. Bei Änderungen vergleicht die Kachel nach fünf Sekunden erneut und kontrolliert den Stand nochmals nach der Übertragung. Sie behält Ansicht, Suche und weiterhin vorhandene Filterwerte. Bei Fehlern erfolgt ein neuer Versuch im nächsten Intervall. Die Kopie vom Desktop auf den Server bleibt ein eigener Schritt. Das Intervall lässt sich im Instanzformular einstellen (0 deaktiviert, mindestens 10 Sekunden bei aktiver Prüfung). Nach einer Änderung die Kachel neu öffnen. Bei einer fehlgeschlagenen Aktualisierung bleibt die zuvor geladene Sammlung sichtbar.

Die Kachel lädt die vollständige Datei einschliesslich persönlicher Notizen über das HTML-SDK. Nur berechtigten Personen Zugriff auf die Instanz geben. Das Modul registriert keinen WebHook und hat keine eigene PIN. Alte WebHooks und Skripte bleiben unabhängig davon bestehen.

Der Leser erwartet das Windows-1252-Textformat mit `<LIST>`, CD-Köpfen und mit `$` abgeschlossenen Datensätzen. Die Ansicht wird im Browser aufgebaut. Bei grossen Sammlungen benötigt jedes geöffnete Gerät Arbeitsspeicher und überträgt die Datei beim Laden erneut. Der optionale CoverCache verwendet die vorhandene Struktur mit `active.txt`, Generationsordner und JPEG-Vorschaubildern bis 250000 Bytes. Das Modul erzeugt keine neuen Cover.

## Entwicklung

`node tests/reader.test.js` prüft den Leser mit synthetischen Daten. Für den Funktionstest in Symcon Ordnerauswahl, Lesetest, Vollbild, Suche, erneutes Laden und Cover prüfen. Die drei Branches starten mit demselben Stand.

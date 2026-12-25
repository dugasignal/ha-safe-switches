# Safe Switches 1.0.1

Safe Switches schützt vor versehentlichem Schalten in Home Assistant ab 2026.12.0.
Automationen greifen weiterhin direkt auf die Originale zu. Die Sperre gilt für
alle Benutzer gemeinsam und bietet keinen Zugriffsschutz.

![Karte mit Beispieldaten](docs/card.png)

## Installation

Öffne **Einstellungen → Marketplace → Über einen GitHub-Link hinzufügen**.
Gib `https://github.com/dugasignal/ha-safe-switches` ein, installiere die
Integration und fahre nach dem Neustart mit Schritt 2 fort.

### Manuelle Installation

1. Sichere deine Konfiguration. Entpacke das Release und kopiere den Ordner
   `custom_components/safe_switches` nach `/config/custom_components/`.
2. Starte Home Assistant neu. Öffne **Einstellungen → Geräte & Dienste →
   Integration hinzufügen → Safe Switches**.
3. Wähle die Originalschalter. Verwende auf Dashboards und in Sprachassistenten
   anschließend die geschützten Schalter. Entferne dort direkte Zugriffe auf die Originale.
4. Füge im Karteneditor **Safe Switches** hinzu. Die Integration lädt die Karte
   automatisch. Aktualisiere nach einem Upgrade den Browsercache.

## Beispiel für einen Kühlschrank

Öffne **Konfigurieren → Schutzregel bearbeiten** und wähle den Kühlschrank.
Wähle **Ausschalten**, aktiviere die Einmalfreigabe und setze die Dauer auf 60 Sekunden.
Einschalten bleibt jederzeit möglich. Der erste Ausschaltbefehl verbraucht die
Freigabe auch dann, wenn das Gerät den Befehl nicht ausführt. Ohne Befehl
sperrt sich der Schalter nach einer Minute. Die Dauer ist ein Kartenstandard.
Der Wert 0 in der Schutzregel übernimmt die Dauer der Karte.

## Karte und Aktionen

```yaml
type: custom:safe-switches-card
title: Küche
areas: [kitchen]
compact: true
confirm: true
unlock_duration: 300
```

Die optionalen Filter `areas` und `entities` wirken gemeinsam. Bei `entities`
sind Originale und geschützte Schalter zulässig. „Sichtbare sperren“ gilt
für die gefilterte Liste. Die Bestätigung gilt nur für diese Karte.
Die Kartendauer 0 oder null gibt bis zur manuellen Sperre oder zum Neustart frei.
Eine Einmalregel bleibt dabei wirksam.

```yaml
action: safe_switches.unlock
target:
  entity_id: switch.kuehlschrank_secured
data:
  once: true
  duration: 60
```

Die Aktion akzeptiert 1 bis 86400 Sekunden. Ohne Dauer gibt es kein Zeitlimit.
`safe_switches.lock` sperrt sofort. Beide Aktionen akzeptieren auch die Original-ID.
Bei Neustart und Änderung der Optionen werden alle Sperren zurückgesetzt und aktiviert.

## Upgrade und Gerätetausch

Ab 1.0.1 schlägt Safe Switches für neue Schalter unabhängig von der Sprache
die Original-ID mit dem Zusatz `_secured` vor. Bestehende IDs bleiben erhalten.
Du kannst sie in den Entitätseinstellungen umbenennen. Prüfe danach Verweise
in Dashboards, Skripten und Automationen. Die Karte erkennt die Schalter
auch mit ihrer bisherigen ID.

Prüfe nach dem Wechsel von 0.1.0 die Sichtbarkeit zuvor versteckter Originale.
Die alte Version hat die Herkunft der Ausblendung nicht gespeichert.
Registrierte Schalter können nach der Einrichtung umbenannt werden.
Bei einem Ersatzgerät mit derselben Entity-ID entferne zuerst die alte Auswahl,
speichere und füge das neue Gerät wieder hinzu. Beim letzten Schalter ist dazu
eine Neueinrichtung der Integration nötig.

[Englische Dokumentation](README.md) · [Änderungen](CHANGELOG.md)

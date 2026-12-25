# Safe Switches

[English](README.md) · [Änderungen](CHANGELOG.md)

Safe Switches legt für ausgewählte Schalter in Home Assistant eine geschützte
Kopie an. So kannst du die Steckdose des Kühlschranks auf dem Dashboard
anzeigen und das Ausschalten erst nach einer Freigabe erlauben. Einschalten
bleibt auf Wunsch jederzeit möglich.

Verwende die geschützte Kopie auf dem Dashboard und für Sprachassistenten.
Automationen, Skripte und Szenen können weiterhin das Original schalten.
Wer Zugriff auf das Original hat, kann die Sperre umgehen.

<img src="docs/card-de.png" width="390" alt="Küche mit gesperrtem Kühlschrank und zeitweise freigegebener Kaffeemaschine">

Voraussetzung ist Home Assistant ab 2026.12.0 mit Frontend und HTTP.
Die Integration unterstützt ausschließlich Entitäten der Domain `switch`.

## Installation

[Safe Switches im Home Assistant Marketplace öffnen](https://my.home-assistant.io/redirect/marketplace_repository/?owner=dugasignal&repository=ha-safe-switches&category=integration)

Alternativ unter **Einstellungen → Marketplace → Über einen GitHub-Link hinzufügen**
`https://github.com/dugasignal/ha-safe-switches` eingeben. In HACS kannst du
dieselbe Adresse als benutzerdefiniertes Repository vom Typ **Integration** eintragen.

Für die manuelle Installation kopierst du den Ordner
`custom_components/safe_switches` aus dem Release nach `/config/custom_components/`.

Starte Home Assistant nach der Installation neu.

## Einrichtung

1. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen → Safe Switches**.
2. Wähle die Originalschalter. Safe Switches blendet sie standardmäßig in der
   Entitätsauswahl aus. Bestehende Dashboard-Karten und Sprachfreigaben bleiben unverändert.
3. Öffne im Dashboard **Bearbeiten → Karte hinzufügen → Nach Karte → Safe Switches**.
   Falls die Karte fehlt, lade den Browser-Tab neu. Die Integration registriert
   die Karte automatisch.

Die geschützte Kopie übernimmt Zustand, Verfügbarkeit, Symbol und Geräteklasse
des Originals. Sperren und Freigeben ändern den Schaltzustand nicht.
Jede Freigabe gilt für alle Benutzer und Dashboards.

## Beispiel für einen Kühlschrank

Öffne **Konfigurieren → Schutzregel bearbeiten** und wähle den Kühlschrank.
Wähle **Ausschalten**, aktiviere die Einmalfreigabe und setze die Dauer auf 60 Sekunden.
Einschalten bleibt jederzeit möglich. Der erste Ausschaltbefehl verbraucht die
Freigabe auch dann, wenn das Gerät den Befehl nicht ausführt. Ohne Befehl
sperrt sich der Schalter nach einer Minute. Die Dauer ist ein Kartenstandard.
Der Wert 0 in der Schutzregel übernimmt die Dauer der Karte.

## Dashboard-Karte

Die Karte gruppiert Schalter nach dem Raum der Originalentität oder ihres Geräts.
Schalter ohne Raum stehen am Ende. Die folgenden Optionen kannst du im
Karteneditor oder per YAML einstellen.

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

## Aktionen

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
Bei Neustart und Änderung der Optionen sperrt die Integration alle geschützten Schalter.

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

# Safe Switches

<!-- ha-marketplace:exclude-start -->
<p align="center">
  <a href="https://github.com/dugasignal/ha-safe-switches/releases/latest"><img src="https://img.shields.io/github/v/release/dugasignal/ha-safe-switches?label=release&amp;color=ec7435&amp;style=flat-square" alt="Aktuelle Version"></a>
  <a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=dugasignal&amp;repository=ha-safe-switches&amp;category=integration"><img src="https://img.shields.io/badge/Marketplace%20%28formerly%20HACS%29-Default-41bdf5?style=flat-square" alt="Safe Switches im Marketplace öffnen"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-77b300?style=flat-square" alt="MIT"></a>
</p>

<p align="center">
  <a href="https://ko-fi.com/nocci"><img src="https://ko-fi.com/img/githubbutton_sm.svg" height="30" alt="Auf Ko-fi unterstützen"></a>
  <a href="https://liberapay.com/nocci/donate"><img src="https://liberapay.com/assets/widgets/donate.svg" height="30" alt="Über Liberapay spenden"></a>
</p>
<!-- ha-marketplace:exclude-end -->

[English](README.md) · [Änderungen](CHANGELOG.md)

Safe Switches legt für ausgewählte Schalter in Home Assistant eine geschützte
Kopie an. So kannst du die Steckdose des Kühlschranks auf dem Dashboard
anzeigen und das Ausschalten erst nach einer Freigabe erlauben. Einschalten
bleibt auf Wunsch jederzeit möglich.

Verwende die geschützte Kopie auf dem Dashboard und für Sprachassistenten.
Automationen, Skripte und Szenen können weiterhin das Original schalten.
Wer Zugriff auf das Original hat, kann die Sperre umgehen.

<!-- ha-marketplace:exclude-start -->
[![Safe Switches im Home Assistant Marketplace öffnen](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=dugasignal&repository=ha-safe-switches&category=integration)
<!-- ha-marketplace:exclude-end -->

<img src="docs/card-de.png" width="390" alt="Küche mit gesperrtem Kühlschrank und zeitweise freigegebener Kaffeemaschine">

Voraussetzung ist Home Assistant ab 2026.12.0 mit Frontend und HTTP.
Die Integration unterstützt ausschließlich Entitäten der Domain `switch`.

## Installation

[Safe Switches im Home Assistant Marketplace öffnen](https://my.home-assistant.io/redirect/marketplace_repository/?owner=dugasignal&repository=ha-safe-switches&category=integration)

Suche unter **Einstellungen → Marketplace** oder in HACS nach **Safe Switches**
und installiere die Integration. Falls sie noch nicht in der Suche erscheint,
wähle **Über einen GitHub-Link hinzufügen** und gib
`https://github.com/dugasignal/ha-safe-switches` ein.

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

## Schalter über die Karte verwalten

Als Administrator öffnest du über das Zahnrad in der Kopfzeile die Liste
der registrierten Schalter. Die Liste gilt für die gesamte Integration, auch
wenn die Karte nur einen Raum zeigt. Suche nach Name, Entitäts-ID oder Raum.
Setze den Haken bei **Manuell** und speichere. Über das Reglersymbol neben
einem Schalter gelangst du direkt zu seiner Schutzregel.

Unter **Schutzregel** kannst du die Richtung, die Einmalfreigabe, die Dauer
und die Sichtbarkeit des Originals ändern. **Globale Einstellung** übernimmt
die Sichtbarkeit aus den Integrationsoptionen. Ein vom Benutzer oder von einer
anderen Integration ausgeblendetes Original bleibt verborgen.

### Schalter per Label auswählen

1. Lege in Home Assistant bei Bedarf ein Label wie „Safe Switches“ an.
2. Wähle es unter **Geräte & Dienste → Safe Switches → Konfigurieren** aus.
   Die manuelle Liste darf bei ausgewähltem Label leer bleiben.
3. Vergib das Label direkt an der Originalentität oder über die Checkbox
   im Verwaltungsdialog. Labels an Geräten oder Räumen zählen nicht.

Auch Schalter, die das Label bereits tragen, werden erfasst. Deaktivierte
Entitäten, Konfigurations- und Diagnoseschalter sowie die geschützten Kopien
sind von der automatischen Auswahl ausgeschlossen.

Ein Schalter bleibt geschützt, solange mindestens ein Haken gesetzt ist.
Wenn du den Label-Haken entfernst, löschst du diese Zuordnung auch in Home
Assistant. Andere Labels bleiben erhalten. Zum Entfernen der geschützten Kopie
und ihrer Regel lösche beide Haken und bestätige die Änderung.

Änderungen an der Auswahl oder den Regeln laden Safe Switches neu. Alle
Freigaben enden dabei. Home Assistant selbst muss nicht neu gestartet werden.

## Beispiel für einen Kühlschrank

Öffne **Konfigurieren → Schutzregel bearbeiten** und wähle den Kühlschrank.
Wähle **Ausschalten**, aktiviere die Einmalfreigabe und setze die Dauer auf 60 Sekunden.
Einschalten bleibt jederzeit möglich. Der erste Ausschaltbefehl verbraucht die
Freigabe auch dann, wenn das Gerät den Befehl nicht ausführt. Ohne Befehl
sperrt sich der Schalter nach einer Minute. Die Dauer ist ein Kartenstandard.
Der Wert 0 in der Schutzregel übernimmt die Dauer der Karte.

## Dashboard-Karte

Die Karte wartet auf das Entitätsregister von Home Assistant und zeigt nur
Schalter an, die Safe Switches registriert hat. Sie gruppiert die Schalter
nach dem Raum der Originalentität oder ihres Geräts.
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
speichere und füge das neue Gerät wieder hinzu. In den Optionen kannst du
auch eine leere Auswahl speichern.

## Fehler melden oder eine Verbesserung vorschlagen

Melde mögliche Sicherheitslücken vertraulich an [reports@devnoc.de](mailto:reports@devnoc.de).
Weitere Hinweise findest du in der [Sicherheitsrichtlinie](https://github.com/dugasignal/ha-safe-switches/security/policy).

Schau zuerst in den Issues auf [GitHub](https://github.com/dugasignal/ha-safe-switches/issues)
und [Forgejo](https://devnoc.de/nocci/ha-safe-switches/issues) nach.
Wenn das Problem schon gemeldet wurde, ergänze dort deine Beobachtungen.
Andernfalls öffne ein Issue auf [GitHub](https://github.com/dugasignal/ha-safe-switches/issues/new/choose)
oder [Forgejo](https://devnoc.de/nocci/ha-safe-switches/issues/new/choose).
Ein Eintrag genügt. Du kannst auf Deutsch oder Englisch schreiben.

Wähle **Fehler melden** und gib die Versionen von Home Assistant Core und
Safe Switches an. Beschreibe deine Schritte, das erwartete Ergebnis und was
tatsächlich passiert ist. Wichtig ist auch, ob du das Original oder die
geschützte Kopie geschaltet hast. Teile nur relevante Ausschnitte und entferne
private Daten, Passwörter und Tokens.

Für **Verbesserung vorschlagen** reicht ein konkretes Beispiel aus deinem
Alltag. Wie sollte sich Safe Switches in dieser Situation verhalten?

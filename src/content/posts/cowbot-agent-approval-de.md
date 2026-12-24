---
title: 'Wer erlaubt einem Agenten, eine Datei zu schreiben?'
slug: 'cowbot-agent-approval'
date: 2026-12-18
lang: 'de'
translation: 'cowbot-agent-approval'
demo: 'agent'
description: 'Warum CowBot das Vorbereiten einer Änderung vom Anwenden trennt und weshalb Freigaben, Worktrees und Audit-Aufzeichnungen unterschiedliche Probleme lösen.'
---

Die meisten Agenten-Demos enden, sobald ein Modell eine plausible Antwort liefert. CowBot beginnt mit einer praktischeren Frage: Was soll geschehen, wenn der nächste Schritt eine Datei schreibt, einen Befehl ausführt oder einen Agenten Arbeit an einen anderen delegieren lässt? Ich entwickle CowBot als quelloffene, lokal-first arbeitende Multi-Agenten-Plattform in Rust. Der schwierige Teil ist nicht nur die Koordination mehrerer Rollen, sondern die Autorität des Menschen ausdrücklich zu erhalten, während Agenten einen Arbeitsbereich teilen.

## Die Berechtigungsgrenze liegt vor dem Tool-Aufruf

CowBot vereint rollenbasierte Agententeams, Aufgaben, Kanäle und Tools in einem Arbeitsbereich. Ein Tool-Aufruf darf nicht allein deshalb laufen, weil ein Modell ihn ausgewählt hat. Vor der Ausführung durchläuft der Aufruf einen Policy- und Freigabepfad, der ihn erlauben, einer Person vorlegen oder ablehnen kann.

Der Standardmodus `Ask` erlaubt schreibgeschützte Aufrufe automatisch, fragt bei Vorgängen mit niedrigem oder höherem Risiko nach und lehnt kritische Vorgänge ab. Regeln im Arbeitsbereich können Erlauben-, Fragen- und Ablehnen-Entscheidungen ergänzen. Ein optionaler Modellprüfer kann die Vorsicht erhöhen, aber die deterministische Risikountergrenze nicht senken; unbekannte oder undurchsichtige Vorgänge fallen an einen Menschen zurück. Das ist eine bewusste Einschränkung: Die Sicherheitsgrenze soll nicht vollständig von demselben Modell abhängen, das die Aktion vorgeschlagen hat.

Der Audit-Pfad hält die Quelle der Entscheidung, die passende Regel, die freigebende Person, den Zeitpunkt und die Operationsargumente fest. Auditing ist kein nachträglicher Anhang an ein Pop-up, sondern Teil des Ausführungsmodells.

## Architektur: ein Kern, zwei Laufzeiten

```text
Desktop UI / CLI
       |
  cowbot-client
       |-- local workspace ----> Rust core ----> SQLite + event bus
       `-- team workspace -----> cowbot-server -> same services + audit
                                      |
                           tools / approvals / worktrees
```

Die Desktop-App betreibt einen lokalen Arbeitsbereich ohne Server. Braucht ein Team gemeinsamen Zustand, kann `cowbot-client` über dasselbe Domänenmodell und dieselbe API-Oberfläche auf einen selbst gehosteten Server wechseln. Der Server führt keine eigene Produktdefinition von Arbeitsbereich, Aufgabe oder Freigabe ein.

Dieses Ein-Kern-Design hat einen Preis: Lokaler und entfernter Modus sind getrennte Datensätze mit Import und Export statt bidirektionaler Synchronisation. Der Gewinn ist, dass sich das lokale Verhalten nicht wie eine Wegwerf-Demo anfühlt. Arbeitsbereiche, Kanäle, Aufgaben, Zuweisungen, Freigaben, Audit-Ereignisse, Gespräche und Erinnerungen können dieselben Persistenzregeln teilen, bevor überhaupt ein Teamserver im Spiel ist.

## Vorbereitung und Ausführung sind verschiedene Vorgänge

Der Freigabe-Prototyp auf dieser Website zeigt die kleinste nützliche Form dieser Grenze: Ein Agent darf eine Änderung vorbereiten, doch eine Person prüft das Ziel, bevor sie das Schreiben erlaubt oder ablehnt. Bei einer Ablehnung bleibt die Datei unverändert. Die Oberfläche ist eine lokale Simulation, während CowBot dieselbe Unterscheidung in seine Aufgaben-Laufzeit überträgt.

Diese Trennung zählt, weil „der Agent hat einen guten Plan“ und „der Arbeitsbereich darf nun geändert werden“ nicht dieselbe Aussage sind. Eine Person muss sehen, was sich ändert, wo es sich ändert und welche Belege oder Argumente den Vorschlag hervorgebracht haben. Das System braucht außerdem einen Ort, an dem festgehalten wird, dass die Person für diesen konkreten Schritt die Verantwortung übernommen hat.

## Isolation, Berechtigung und Audit beantworten verschiedene Fragen

CowBot führt Aufgaben außerdem in Projekt-Worktrees mit Branch, Diff und Verwerfen-Aktion aus. Es liegt nahe, das als Ersatz für eine Freigabe zu sehen. Das ist es nicht. Ein Worktree beantwortet, wo eine Änderung landet und wie sie isoliert oder verworfen werden kann. Ein Freigabemodus beantwortet, wer eine riskante Operation ausführen darf. Eine Audit-Aufzeichnung beantwortet, was später geschehen ist.

Das Repository behandelt diese Mechanismen als orthogonal. Ein Worktree dient der Isolation und parallelen Arbeit und erteilt nicht stillschweigend Berechtigungen. Ebenso macht eine Freigabe eine Änderung nicht wert, behalten zu werden. Teams brauchen beides: begrenzte Ausführung und einen wiederherstellbaren Arbeitsbereich.

## Was umgesetzt ist und was begrenzt bleibt

CowBots lokales und Offline-MVP der Phase 1 ist abgeschlossen, und die selbst gehostete Teamarbeit der Phase 2 läuft noch. Das Repository dokumentiert eine funktionsfähige Rust-Laufzeit, CLI, Desktop-App und einen selbst gehosteten Server, einschließlich Rollen, Einladungen, Kollaborations-API, Docker-Bereitstellung und Persistenz des Arbeitsbereichs.

Mehrere Grenzen bleiben ausdrücklich bestehen:

- Die aktuelle Orchestrierung dreht sich um einzelne Agenten und sequenzielle Crews; ein hierarchischer Manager und DAG-Orchestrierung sind zurückgestellt.
- Lokale Arbeitsbereichs-Tools und Projekt-Worktrees bleiben auf der Maschine, die den Arbeitsbereich geöffnet hat. Serverseitige Agenten-Turns erfordern eine ausdrückliche Servermodell-Konfiguration.
- Ein Aufgaben-Worktree beginnt als leerer Checkout. Er kopiert keine ignorierten Dateien wie `.env` und führt keine Projektsetup-Skripte aus; Versionskontrolle und Projektdokumentation bleiben daher wichtig.
- Ein Freigabe-Gate begrenzt, welche Tool-Aufrufe ausgeführt werden dürfen. Es belegt nicht, dass eine vorgeschlagene Änderung korrekt ist; kritische oder undurchsichtige Vorgänge brauchen eine sorgfältige Prüfung durch Menschen.

## Designlehre

Ein nützlicher Agenten-Arbeitsbereich sollte drei Fragen leicht beantworten können: Was ändert sich gleich, wer hat es autorisiert und wie stelle ich den Zustand wieder her, wenn das Ergebnis falsch ist? CowBots Architektur deutet auf eine einfache Regel: eine konkrete Operation mit sichtbarem Kontext freigeben, nicht einen vagen Vorschlag eines Modells.

[Den Freigabe-Prototyp ausprobieren](/de/#demo-agent), das [CowBot-Repository](https://github.com/BerryUIKI/CowBot) ansehen und die [Architektur](https://github.com/BerryUIKI/CowBot/blob/main/docs/ARCHITECTURE.md), das [ADR zu Risiko und Freigabe](https://github.com/BerryUIKI/CowBot/blob/main/docs/ADR/0003-risk-classification-and-approval.md) sowie die [aktuellen Einschränkungen](https://github.com/BerryUIKI/CowBot/blob/main/docs/LIMITATIONS.md) lesen.

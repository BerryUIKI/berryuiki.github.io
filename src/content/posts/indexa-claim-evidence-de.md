---
title: 'Kann eine Leserin jede Aussage prüfen?'
slug: 'indexa-claim-evidence'
date: 2026-12-18
lang: 'de'
translation: 'indexa-claim-evidence'
demo: 'evidence'
description: 'Warum Indexa Dateiidentität, Parsing, Indexierung, Zitationsanker und die Herkunft von Aussagen trennt, bevor Abruf entsteht.'
---

Ein Zitat kann überzeugend wirken und trotzdem schwach sein. Wenn eine Antwort behauptet, eine Aussage werde durch ein Dokument gestützt, sollte eine Leserin die genaue Passage öffnen, ihren Kontext sehen und erkennen können, ob der Satz aus der Quelle selbst stammt oder vom Modell abgeleitet wurde. Indexa ist mein lokal-first arbeitender KI-Wissensarbeitsbereich, und er beginnt mit diesem Prüfproblem statt mit einem Chatfenster.

Indexa befindet sich derzeit auf seiner Engineering-Basis: Datenmodell, lokale Dienstgrenze und Evaluationsumgebung existieren, während Abruf und nutzerseitige Forschungsfunktionen als Nächstes folgen. Diese Notiz hält die Entscheidungen fest, die geklärt sein müssen, bevor eine ausgefeilte Antwortoberfläche vertrauenswürdig sein kann.

## Warum eine Chunk-ID ein schwaches Zitat ist

Eine typische Retrieval-Pipeline zerlegt Dokumente in Chunks, erzeugt Embeddings und speichert deren IDs neben generierten Sätzen. Das funktioniert, bis sich die Chunk-Größe ändert, das Embedding-Modell ersetzt, der Parser aktualisiert oder die Originaldatei umbenannt oder bearbeitet wird. Chunk-Grenzen sind abgeleitet, und Seitenzahlen hängen vom Parser ab. Ein Zitat, das auf einem von beiden beruht, verweist auf ein temporäres Verarbeitungsartefakt und nicht auf die Quelle.

Indexa behandelt ein Zitat stattdessen als stabilen Link in eine unveränderliche Extraktion. Ein `Chunk` ist nur eine Abrufeinheit. Kein Belegelement, keine Aussage und keine Artefaktversion darf auf eine Chunk-ID zeigen.

## Architektur: Identität, Extraktion und Belege sind getrennt

```text
Tauri desktop shell
        | loopback HTTP + token
Python core / local API
        |
  identity chain + parser + index generation
        |
  SQLite metadata / outbox --- vector collection per KB
        |
  Claim -> EvidenceLink -> EvidenceSpan
             |
      ArtifactVersion
```

Die Desktop-Hülle überwacht einen lokalen Python-Kern und spricht mit ihm über eine Loopback-API mit ausdrücklichem Start- und Authentifizierungsvertrag. Dieser Kern besitzt die Invarianten: Dateiidentität, Schema-Migrationen, Isolierung der Wissensbasis, Indexkonsistenz und das Evidenzmodell. Die Vektorsuche ist ein Adapter neben dem Metadatenspeicher, nicht das System of Record.

Eine Wissensbasis ist die wichtigste Sicherheitsgrenze. Das MVP verwendet eine SQLite-Datenbank pro Installation, mit `kb_id`, erzwungen durch Schema und zusammengesetzte Fremdschlüssel, dazu ein Schema-Audit beim Start und Isolations-Kanarientests. Vektoren sind je Wissensbasis in einer Collection getrennt. SQLite kann keine Zeilenebene-Sicherheit bieten; daher müssen Speicherschicht und Tests den Geltungsbereich erzwingen, bis eine Server-Edition stärkere Mandantentrennung ergänzen kann.

## Drei Trennungen, die falsche Zitate verhindern

Die erste Trennung liegt zwischen Identität, Parsing und Indexierung. Die Kette lautet `Source -> Location -> ContentVersion -> Extraction -> IndexGeneration`. Die Erkennung von Umbenennungen und Verschiebungen nutzt zuerst die native Dateiidentität und fällt dann auf den Inhalt-Hash zurück; Pfade sind nur Hinweise. Eine geänderte Datei erzeugt eine neue Inhaltsversion. Erneutes Parsing erzeugt eine neue Extraktion für dieselbe Version. Ein anderes Embedding-Modell oder ein anderer Chunker erzeugt eine neue Indexgeneration. Keines dieser Ereignisse schreibt stillschweigend ein altes Zitat um.

Die zweite Trennung liegt zwischen einem Evidenzanker und einem Abruf-Chunk. Ein Evidenz-Span speichert eine unveränderliche `extraction_id`, Unicode-Codepoint-Offsets, einen Hash des exakt zitierten Texts und optionale Seiten- oder Abschnittsmetadaten. Fehlt eine Extraktion oder ist sie beschädigt, wird das Zitat ungültig, statt auf neueren Text umgeleitet zu werden. Referenzierte Extraktionen können nicht ohne Impact-Analyse und ausdrückliche Bestätigung gelöscht werden.

Die dritte Trennung liegt zwischen dem, was eine Quelle sagt, und dem, was das System folgert. Jede Aussage hat einen unveränderlichen Ursprung: source, AI oder user. Beziehungen wie supports, contradicts, qualifies, cites und mentions sind typisierte Links mit Grundlage, Stärke, Konfidenz und Methodenversion. Mehrstufige KI-Schlussfolgerungen verlangen ausdrückliche Inferenzschritte, und eine generierte Aussage darf niemals als Quellaussage erscheinen. Eine Prüfaufzeichnung ist nötig, bevor ein Zitat als Beleg erscheinen kann.

Dieses Modell ist absichtlich schwerer als Fußnotennummern im Fließtext. Es macht Zitationsgenauigkeit prüfbar und bewahrt den Unterschied zwischen drei Fragen, die oft zu einem Konfidenzwert verschmelzen: Hat der Extraktor den Span korrekt gelesen, ist die Beziehung verlässlich und ist die Aussage selbst wahrscheinlich wahr?

## Was heute umgesetzt ist

Das aktuelle Repository enthält Schema v1, Migrationen, Schema- und Isolations-Audits, die lokale HTTP-API und eine Tauri-Hülle, die den Python-Kern überwacht. Dazu kommt eine Evaluationsumgebung mit einem Korpus von 50 Dokumenten: 30 synthetische Dokumente und 20 öffentliche Ausschnitte. Die Manifest-Prüfung kontrolliert jeden committeten Dokument-Digest und jeden Gold-Span gegen Dokument und Zitat-Hash.

Abruf, Reranking, Einzelantworten mit Zitaten und der größere Claim-Graph werden nicht als fertige Funktionen dargestellt. Sie sind die nächsten Implementierungsgates. Das Claim-Evidence-ADR ist akzeptierte Architektur und keine Aussage, dass ein vollständiger Research-Assistent schon verfügbar ist.

## Offene Fragen

Mehrere Entscheidungen brauchen noch Belege:

- Sollten Quellaussagen bei der Aufnahme für jedes Dokument extrahiert werden oder erst, wenn ein Dokument in einen Research-Workflow eintritt? Extraktion bei der Aufnahme hilft beim dokumentübergreifenden Vergleich, kostet aber Zeit und Aufwand.
- Welche semantische Prüfmethode soll support-Beziehungen veröffentlichen: ein NLI-Modell, ein LLM-Judge oder eine Kombination? Welcher Schwellenwert ist für Zitationspräzision akzeptabel?
- Wann soll ein `ClaimCluster` gleichwertige Aussagen über Dokumente hinweg gruppieren, ohne ihre ursprüngliche Zuordnung zu löschen?
- Wie viel vom Evidenzgraphen soll die erste Research-Oberfläche zeigen? Nur Zitate sind einfacher, ein aufklappbares Evidenzpanel macht Widersprüche und Unsicherheit sichtbar.
- Wie lange sollen alte Extraktionen, Snapshots und betroffene Artefaktversionen aufbewahrt werden, wenn der Speicher knapp ist?

## Designlehre

Ein vertrauenswürdiges Zitat ist keine dekorative Fußnote. Es ist eine versionierte Datenstruktur, die Parsing, Indexierung und Quelländerungen übersteht und den Unterschied zwischen einer Quellbehauptung und einer KI-Inferenz bewahrt. Abrufqualität zählt, aber Prüfqualität macht das Ergebnis für Forschung nutzbar.

[Den Beleg-Prototyp ausprobieren](/de/#demo-evidence), das [Indexa-Repository](https://github.com/BerryUIKI/Indexa) ansehen und das [Architektur-Review](https://github.com/BerryUIKI/Indexa/blob/main/docs/architecture-review-2026-11-29.md), das [ADR zu Zitationsankern](https://github.com/BerryUIKI/Indexa/blob/main/docs/adr/0006-citation-anchors.md), das [Claim–Evidence-ADR](https://github.com/BerryUIKI/Indexa/blob/main/docs/adr/0007-claim-evidence-model.md) sowie [Schema v1](https://github.com/BerryUIKI/Indexa/blob/main/docs/schema-v1.md) lesen.

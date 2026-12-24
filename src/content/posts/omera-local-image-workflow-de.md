---
title: 'Warum ein Bild leichter zu finden ist als der Versuch dahinter'
slug: 'omera-local-image-workflow'
date: 2026-12-18
lang: 'de'
translation: 'omera-local-image-workflow'
demo: 'collection'
description: 'Was Omeras lokal-first Bildarchiv über das Bewahren von Prompts, das Gruppieren von Versuchen und den Weg zu einem kreativen Arbeitsbereich lehrt.'
---

Generative Bildwerkzeuge machen es leicht, ein Bild zu erzeugen. Sie erschweren etwas anderes: drei Wochen später zu einer Gruppe von Versuchen zurückzukehren, sich zu erinnern, welcher Prompt und Seed das Bild hervorgebracht hat, Varianten zu vergleichen und das zu behalten, das funktioniert hat. Omera ist meine Antwort auf dieses Problem. Es ist ein lokaler Asset-Manager und Prompt-Studio für KI-generierte Bilder, und Version 1.0.0 wurde am 2026-12-13 veröffentlicht.

Omera begann mit einer einfachen Beobachtung: Die nützlichen Informationen stecken oft schon in der Datei. Eine generierte PNG kann den positiven und negativen Prompt, Modell, Sampler, Schritte, CFG, Seed, Abmessungen und manchmal den vollständigen Workflow-Graphen tragen. Wenn das Archiv diese Metadaten zuerst liest, muss es nicht aus Dateinamen oder Vorschaubildern raten.

## Architektur: Die Galerie liest aus einem Index statt einen Ordner zu durchsuchen

```text
Vue 3 Studio UI (grid / table / inspector)
                  |
            Tauri IPC shell
                  |
  domain | metadata | scan | storage
  tagger (WD14 ONNX) + clip (CLIP / SigLIP ONNX)
        |                    |
   SQLite WAL          local files / thumbnails
```

Omera baut auf Tauri 2, Rust, Vue 3, TypeScript und SQLite. Die Tauri-Hülle bleibt dünn: Eingaben prüfen, den schmalen benötigten Zustand holen, eine Rust-Crate aufrufen und einen Wert zurückgeben. Schwere Scan-, Metadaten-, Vorschaubild- und optionale ONNX-Inferenzarbeit lebt im Rust-Workspace. SQLite läuft im WAL-Modus, sodass das Browsen weitergehen kann, während Hintergrundscans neue Dateien abgleichen.

Die Architektur macht die Galerie-Nutzbarkeit zu einem Speicher- und Renderingproblem. Die Oberfläche rendert aus der indizierten Datenbank, bevor irgendein Dateisystemabgleich beginnt. Keyset-Paginierung, binäre Suche pro Spalte für die Sichtbarkeit im Wasserfall, frameweise zusammengefasste Scroll-Updates und bedarfsgesteuerte Vorschaubilder halten die Arbeit nahe am sichtbaren Bereich, statt bei jedem Scrollen die ganze Bibliothek zu durchsuchen.

Omeras veröffentlichter Benchmark für eine warme Datenbank meldet 143,55 ms bis zu einer nutzbaren Galerie mit 50.000 Bildern und keine langen Main-Thread-Aufgaben beim schnellen Ziehen des Scrollbalkens. Das sind Implementierungsmessungen und kein universelles Versprechen; die wichtige Designentscheidung ist, dass die Galerie nicht auf einen vollständigen Dateisystemdurchlauf wartet, bevor sie nützlich wird.

## Drei Kompromisse hinter dem lokalen Archiv

**Metadaten kommen aus der Datei, aber die Formate sind nicht einheitlich.** Omera gewinnt Prompts und Parameter aus WebUI, ComfyUI, NovelAI, Fooocus, InvokeAI und anderen Formaten zurück und kann einen Workflow neu aufbauen, wenn eine Karte zurück in ComfyUI oder WebUI gezogen wird. So bleibt der Weg zwischen einem Ergebnis und den Einstellungen, die es erzeugt haben, erhalten. Der Preis ist eine Parser-Oberfläche, die Generatoränderungen folgen muss; Unterstützung bedeutet Dateiformat-Interoperabilität und keine Zugehörigkeit zu diesen Werkzeugen.

**Filtern ist nicht Gruppieren.** Filtern verengt eine Sammlung, lässt aber jedes Element an seinem Platz. Gruppieren verlangt eine dauerhafte Entscheidung darüber, welche Ergebnisse zu einem Versuch gehören. Omeras Burst-Stacking schlägt Gruppen anhand normalisierter Prompt-Ähnlichkeit, Modellkontext und einem Zeitfenster der Generierung vor und lässt eine Person dann einen Stapel aufklappen, sein Titelbild wählen, Mitglieder vergleichen oder alles wieder flach machen. Die Entscheidung ist bewusst umkehrbar, weil automatisches Gruppieren falsch liegen kann.

**Zugriff ohne Kopie und verwalteter Speicher lösen verschiedene Bedürfnisse.** Ein External-Link-Ordner wird an seinem Ort indexiert, ohne Dateien zu kopieren. Ein verwalteter Vault gibt Omera die Kontrolle über Aufnahme und Bereinigung. Ein AIGC-Pipeline-Ordner überwacht Generatorausgaben, wartet, bis Dateien fertig geschrieben sind, und erntet neue Ergebnisse ein. Verknüpfte Ordner verringern Duplikate und erhalten bestehende Workflows, während verwalteter Speicher stärkere Bereinigungs- und Wiederherstellungskontrolle bieten kann. Jede Bibliothek als einen Modus zu behandeln, würde einen schlechten Kompromiss erzwingen.

## Was 1.0 noch nicht löst

Omera 1.0 ist ein echtes lokales Archiv, aber seine Grenzen sind dokumentiert:

- Reference-to-generation wurde über 1.0.0 hinaus zurückgestellt. Omera kann Prompts und Workflows erfassen, ordnen und zurückgeben, doch eine behaltene Referenz in die nächste Generierung zu verwandeln ist noch Arbeit nach 1.0.
- Remote-Medien-Mirroring ist nur Upload. Pull von remote nach lokal, ETag-Delta-Abgleich und bidirektionale Synchronisation bleiben geplant.
- Palettenindexierung, der LAN-Webbegleiter und weitere facettierte Analysen stehen auf der Roadmap nach 1.0.
- Die Laufzeit ist SQLite. Historische MySQL- und PostgreSQL-Checklisten beschreiben Prototypenarbeit, kein heute verfügbares Ende-zu-Ende-Remote-Backend.
- Die Bewegungs-Facette braucht noch Validierung mit echten Medien, bevor dieser Meilenstein mit Belegen als abgeschlossen gelten kann.

Das Archiv ist daher gut darin, Kontext zu erhalten und einer Person die Rückkehr zu einer Gruppe von Versuchen zu erleichtern. Es beansprucht noch nicht, den vollständigen Kreislauf generate → review → reuse zu schließen.

## Von Omera zu einem auswahlbasierten Arbeitsbereich

Die Arbeit an Omera hat ein zweites Problem geklärt: Wenn die Sammlung geordnet ist, wie sollte die nächste kreative Aktion aussehen? Ein separates Projekt erforscht diese Frage über eine auswahlbasierte Arbeitsfläche für lokale Engines wie ComfyUI und WebUI oder vom Nutzer bereitgestellte Cloud-APIs, ohne die Knotenverdrahtung als primäre Oberfläche zu zeigen.

Seine Architektur beschreibt fünf Ausführungsporttypen, übergeordnete Aktionen, versionierte Projekte, unveränderliche Aufgabenaufzeichnungen, deterministische Cache-Schlüssel, isolierte verwaltete Laufzeiten und einen lokalen Loopback-Dienst. Das sind Implementierungsspezifikationen. Das Repository sagt ausdrücklich, dass die Abnahme eines realen Releases nicht abgeschlossen ist: echte Engine-Inferenz, autorisierte Cloud-Wege und eine Installation auf einem sauberen Rechner brauchen noch Verifikation.

Die Verbindung zwischen den beiden Projekten ist konzeptionell und keine Behauptung, dass sie schon ein Produkt sind. Omera bewahrt die Belege vergangener Versuche. Die angrenzende Erkundung untersucht, wie sich die Kosten des nächsten Versuchs senken lassen, während Ausführungszustand, Assets und Fehlermodi sichtbar bleiben.

## Designlehre

Die Grundeinheit eines kreativen Archivs ist keine Datei. Es ist ein Versuch mit Kontext: ein Prompt, ein Modell, ein Seed, Parameter, Varianten und das menschliche Urteil darüber, was bleiben soll. Ein lokal-first Werkzeug sollte diesen Kontext bewahren, Gruppierung umkehrbar machen und Exportwege offen halten. Erst dann kann eine Sammlung ein nützlicher Teil des kreativen Prozesses werden.

[Den Sammlungs-Prototyp ausprobieren](/de/#demo-collection), das [Omera-Repository](https://github.com/BerryUIKI/Omera) ansehen und die [Architektur](https://github.com/BerryUIKI/Omera/blob/main/docs/ARCHITECTURE.md), das [Design für Aufnahme und Stacking](https://github.com/BerryUIKI/Omera/blob/main/docs/INGESTION_AND_STACKING.md) sowie die [Performance-Notizen](https://github.com/BerryUIKI/Omera/blob/main/docs/PERFORMANCE.md) lesen. Für die angrenzende Erkundung eines kreativen Arbeitsbereichs siehe dieses [öffentliche Repository](https://github.com/BerryUIKI/AI-Studio) und seine [Produktvision](https://github.com/BerryUIKI/AI-Studio/blob/main/docs/PRODUCT_VISION.md).

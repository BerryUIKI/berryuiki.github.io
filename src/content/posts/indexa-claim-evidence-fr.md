---
title: 'Un lecteur peut-il vérifier chaque affirmation ?'
slug: 'indexa-claim-evidence'
date: 2026-12-18
lang: 'fr'
translation: 'indexa-claim-evidence'
demo: 'evidence'
description: 'Pourquoi Indexa sépare identité des fichiers, parsing, indexation, ancres de citation et origine des affirmations avant de construire la récupération.'
---

Une citation peut sembler convaincante tout en restant fragile. Si une réponse affirme qu’une source appuie une proposition, le lecteur devrait pouvoir ouvrir le passage exact, voir son contexte et savoir si la phrase vient de la source elle-même ou du modèle. Indexa est mon espace de travail de connaissances IA local-first, et il commence par ce problème de vérification plutôt que par une boîte de chat.

Indexa se trouve actuellement à sa base d’ingénierie : le modèle de données, la frontière du service local et le harnais d’évaluation existent, tandis que la récupération et les fonctions de recherche grand public viennent ensuite. Cette note consigne les décisions qui doivent être tranchées avant qu’une interface de réponse soignée puisse être digne de confiance.

## Pourquoi un identifiant de chunk est une citation faible

Un pipeline de récupération classique découpe les documents en chunks, calcule leurs embeddings et stocke leurs identifiants à côté des phrases générées. Cela fonctionne jusqu’à ce que la taille des chunks change, que le modèle d’embedding soit remplacé, que le parseur soit mis à jour ou que le fichier d’origine soit renommé ou modifié. Les frontières de chunk sont dérivées, et les numéros de page dépendent du parseur. Une citation fondée sur l’un ou l’autre renvoie à un artefact de traitement temporaire, pas à la source.

Indexa traite au contraire une citation comme un lien stable vers une extraction immuable. Un `Chunk` n’est qu’une unité de récupération. Aucun élément de preuve, aucune affirmation et aucune version d’artefact n’a le droit de pointer vers un identifiant de chunk.

## Architecture : identité, extraction et preuves sont séparées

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

La coque de bureau supervise un cœur Python local et lui parle par une API loopback avec un contrat explicite de lancement et d’authentification. Ce cœur porte les invariants : identité des fichiers, migrations de schéma, isolation des bases de connaissances, cohérence de l’index et modèle de preuves. La recherche vectorielle est un adaptateur à côté du magasin de métadonnées, pas le système de référence.

Une base de connaissances est la principale frontière de sécurité. Le MVP utilise une base SQLite par installation, avec `kb_id` imposé par le schéma et des clés étrangères composites, plus un audit de schéma au démarrage et des tests canaris d’isolation. Les vecteurs sont séparés par collection et par base. SQLite ne peut pas fournir de sécurité au niveau des lignes ; la couche de stockage et les tests doivent donc faire respecter ce périmètre jusqu’à ce qu’une édition serveur ajoute un contrôle multi-locataires plus fort.

## Trois séparations qui empêchent les fausses citations

La première séparation se situe entre identité, parsing et indexation. La chaîne est `Source -> Location -> ContentVersion -> Extraction -> IndexGeneration`. La détection des renommages et déplacements privilégie l’identité native du fichier, puis le hash du contenu en secours ; les chemins ne sont que des indices. Modifier un fichier crée une nouvelle version de contenu. Re-analyser crée une nouvelle extraction pour la même version. Changer de modèle d’embedding ou de découpeur crée une nouvelle génération d’index. Aucun de ces événements ne réécrit silencieusement une ancienne citation.

La deuxième séparation se situe entre une ancre de preuve et un chunk de récupération. Un span de preuve enregistre un `extraction_id` immuable, des décalages en points de code Unicode, un hash du texte cité exact et des métadonnées facultatives de page ou de section. Si une extraction manque ou est corrompue, la citation devient invalide au lieu d’être redirigée vers un texte plus récent. Les extractions référencées ne peuvent pas être supprimées sans analyse d’impact et confirmation explicite.

La troisième séparation se situe entre ce que dit une source et ce que conclut le système. Chaque affirmation a une origine immuable : source, AI ou user. Les relations telles que supports, contradicts, qualifies, cites et mentions sont des liens typés avec base, force, confiance et version de méthode. Les conclusions IA à plusieurs sauts exigent des étapes d’inférence explicites, et une affirmation générée ne doit jamais être affichée comme une affirmation de source. Un dossier de vérification est requis avant qu’une citation puisse apparaître comme appui.

Ce modèle est volontairement plus lourd que des numéros de note en ligne. Il rend la précision des citations testable et préserve la différence entre trois questions souvent fondues en un seul score de confiance : l’extracteur a-t-il lu correctement le span, la relation est-elle fiable, et la proposition elle-même est-elle probablement vraie ?

## Ce qui est implémenté aujourd’hui

Le dépôt actuel contient le schéma v1, les migrations, les audits de schéma et d’isolation, l’API HTTP locale et une coque Tauri qui supervise le cœur Python. Il comprend aussi un harnais d’évaluation sur un corpus de 50 documents : 30 documents synthétiques et 20 extraits publics. La validation du manifeste vérifie chaque résumé de document commité et chaque gold span par rapport à son document et au hash de citation.

La récupération, le reranking, les réponses à un tour avec citations et le graphe d’affirmations plus large ne sont pas présentés comme des fonctions terminées. Ce sont les prochaines étapes d’implémentation. L’ADR claim-evidence est une architecture acceptée, pas l’affirmation qu’un assistant de recherche complet est déjà disponible.

## Questions ouvertes

Plusieurs décisions attendent encore des preuves :

- Les affirmations de source doivent-elles être extraites à l’ingestion pour chaque document, ou seulement quand un document entre dans un parcours de recherche ? L’extraction à l’ingestion aide la comparaison entre documents mais ajoute coût et latence.
- Quelle méthode de vérification sémantique doit publier la relation supports : un modèle NLI, un juge LLM ou une combinaison ? Quel seuil est acceptable pour la précision des citations ?
- Quand introduire un `ClaimCluster` pour regrouper des affirmations équivalentes entre documents sans effacer leur attribution d’origine ?
- Quelle part du graphe de preuves la première interface de recherche doit-elle exposer ? Les citations seules sont plus simples, tandis qu’un panneau de preuves dépliable rend les contradictions et l’incertitude visibles.
- Combien de temps conserver les anciennes extractions, les instantanés et les versions d’artefact touchées lorsque le stockage est contraint ?

## Leçon de conception

Une citation fiable n’est pas une note décorative. C’est une structure de données versionnée qui survit au parsing, à l’indexation et aux changements de source, et qui doit préserver la différence entre une assertion de source et une inférence IA. La qualité de la récupération compte, mais c’est la qualité de la vérification qui rend le résultat utilisable pour la recherche.

[Essayer le prototype de preuves](/fr/#demo-evidence), consulter le [dépôt Indexa](https://github.com/BerryUIKI/Indexa) et lire la [revue d’architecture](https://github.com/BerryUIKI/Indexa/blob/main/docs/architecture-review-2026-11-29.md), l’[ADR sur les ancres de citation](https://github.com/BerryUIKI/Indexa/blob/main/docs/adr/0006-citation-anchors.md), l’[ADR Claim–Evidence](https://github.com/BerryUIKI/Indexa/blob/main/docs/adr/0007-claim-evidence-model.md) et le [schéma v1](https://github.com/BerryUIKI/Indexa/blob/main/docs/schema-v1.md).

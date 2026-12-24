---
title: 'Pourquoi retrouver une image est plus facile que retrouver l’essai'
slug: 'omera-local-image-workflow'
date: 2026-12-18
lang: 'fr'
translation: 'omera-local-image-workflow'
demo: 'collection'
description: 'Ce que l’archive d’images local-first d’Omera enseigne sur la conservation des prompts, le regroupement des essais et la construction d’un espace de création.'
---

Les outils d’images génératives rendent la production d’une image facile. Ils rendent autre chose plus difficile : revenir trois semaines plus tard à une série d’essais, se rappeler quel prompt et quelle seed l’ont produite, comparer les variantes et garder celle qui a fonctionné. Omera est ma réponse à ce problème. C’est un gestionnaire d’actifs local et un studio de prompts pour les images générées par IA, et la version 1.0.0 est sortie le 2026-12-13.

Omera est né d’une observation simple : l’information utile se trouve souvent déjà dans le fichier. Un PNG généré peut contenir les prompts positif et négatif, le modèle, le sampler, les étapes, le CFG, la seed, les dimensions et parfois le graphe complet du workflow. Si l’archive lit d’abord ces métadonnées, elle n’a pas à deviner à partir des noms de fichiers ou des vignettes.

## Architecture : la galerie lit depuis un index, pas en parcourant les dossiers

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

Omera repose sur Tauri 2, Rust, Vue 3, TypeScript et SQLite. La coque Tauri reste mince : valider l’entrée, prendre le strict état nécessaire, appeler une crate Rust et renvoyer une valeur. Le scan lourd, l’analyse des métadonnées, le travail des vignettes et l’inférence ONNX facultative vivent dans l’espace de travail Rust. SQLite fonctionne en mode WAL pour que la navigation continue pendant que des scans en arrière-plan réconcilient les nouveaux fichiers.

Cette architecture fait de la réactivité de la galerie un problème de stockage et de rendu. L’interface s’affiche depuis la base indexée avant qu’une réconciliation complète du système de fichiers ne commence. La pagination keyset, la recherche binaire par colonne pour la visibilité en cascade, les mises à jour de défilement regroupées par frame et les vignettes à la demande gardent le travail près du viewport visible au lieu de parcourir toute la bibliothèque à chaque défilement.

Le benchmark publié par Omera sur une base chaude rapporte 143,55 ms pour une galerie utilisable de 50 000 images et aucune tâche longue sur le thread principal pendant un glissement rapide de la barre de défilement. Ce sont des mesures d’implémentation, pas une promesse universelle ; le choix de conception important est que la galerie ne bloque pas sur un passage complet du système de fichiers avant de devenir utile.

## Trois compromis derrière l’archive locale

**Les métadonnées viennent du fichier, mais les formats ne sont pas universels.** Omera récupère les prompts et paramètres depuis WebUI, ComfyUI, NovelAI, Fooocus, InvokeAI et d’autres formats, et peut reconstruire un workflow quand une carte est glissée vers ComfyUI ou WebUI. Cela préserve le chemin entre un résultat et les réglages qui l’ont produit. Le coût est une surface de parseurs qui doit suivre les changements des générateurs, et « prend en charge ComfyUI » signifie une interopérabilité de formats de fichiers, pas une affiliation avec ces outils.

**Filtrer n’est pas regrouper.** Le filtrage resserre une collection sans déplacer les éléments. Le regroupement exige une décision persistante sur les résultats qui appartiennent à un même essai. Le burst stacking d’Omera propose des groupes à partir de la similarité normalisée des prompts, du contexte du modèle et d’une fenêtre temporelle de génération, puis laisse une personne déplier une pile, choisir sa couverture, comparer ses membres ou l’aplatir de nouveau. La décision est délibérément réversible, car le regroupement automatique peut se tromper.

**L’accès sans copie et le stockage géré répondent à des besoins différents.** Un dossier External Link est indexé là où il se trouve, sans copie de fichiers. Un vault géré donne à Omera la maîtrise de l’ingestion et du nettoyage. Un dossier de pipeline AIGC surveille la sortie du générateur, attend la fin d’écriture des fichiers et récolte les nouveaux résultats. Les dossiers liés réduisent la duplication et préservent les workflows existants, tandis que le stockage géré peut offrir un contrôle plus fort du nettoyage et de la récupération. Traiter chaque bibliothèque comme un seul mode forcerait un mauvais compromis.

## Ce que la 1.0 ne résout pas encore

Omera 1.0 est une vraie archive locale, mais ses limites sont documentées :

- Reference-to-generation a été reporté après la 1.0.0. Omera peut capturer, organiser et restituer les prompts et workflows, mais transformer une référence conservée en génération suivante reste un travail post-1.0.
- La mise en miroir des médias distants est en envoi uniquement. Le rapatriement distant vers local, la réconciliation delta par ETag et la synchronisation bidirectionnelle restent prévus.
- L’indexation des palettes, le compagnon web sur réseau local et des analyses à facettes plus poussées figurent sur la feuille de route post-1.0.
- Le moteur d’exécution est SQLite. Les anciennes listes MySQL et PostgreSQL décrivent des prototypes, pas un backend distant de bout en bout disponible aujourd’hui.
- La facette mouvement a encore besoin d’une validation sur des médias réels avant que ce jalon soit considéré comme clos sur le plan des preuves.

L’archive excelle donc à préserver le contexte et à aider une personne à revenir à une série d’essais. Elle ne prétend pas encore fermer la boucle complète génération → revue → réutilisation.

## D’Omera vers un espace de travail fondé sur la sélection

Le travail sur Omera a éclairci un second problème : si la collection est organisée, comment l’action créative suivante doit-elle se dérouler ? Un projet distinct explore cette question à travers un canevas fondé sur la sélection, au-dessus de moteurs locaux comme ComfyUI et WebUI, ou d’API cloud fournies par l’utilisateur, sans exposer le câblage de nœuds comme interface principale.

Son architecture décrit cinq types de ports d’exécution, des actions de haut niveau, des projets versionnés, des enregistrements de tâches immuables, des clés de cache déterministes, des runtimes gérés isolés et un service loopback local. Ce sont des spécifications d’implémentation. Le dépôt indique explicitement que l’acceptation d’une version réelle n’est pas terminée : l’inférence sur un vrai moteur, les parcours cloud autorisés et l’installation sur une machine vierge demandent encore vérification.

Le lien entre les deux projets est conceptuel, ce n’est pas l’affirmation qu’ils sont déjà un seul produit. Omera préserve les preuves des essais passés. L’exploration voisine cherche comment réduire le coût de l’essai suivant tout en gardant visibles l’état d’exécution, les actifs et les modes de défaillance.

## Leçon de conception

L’unité de base d’une archive créative n’est pas un fichier. C’est un essai avec son contexte : un prompt, un modèle, une seed, des paramètres, des variantes et le jugement humain sur ce qu’il faut garder. Un outil local-first doit préserver ce contexte, rendre le regroupement réversible et garder ouvertes les voies d’export. Alors seulement une collection devient une partie utile du processus créatif.

[Essayer le prototype de collection](/fr/#demo-collection), consulter le [dépôt Omera](https://github.com/BerryUIKI/Omera) et lire l’[architecture](https://github.com/BerryUIKI/Omera/blob/main/docs/ARCHITECTURE.md), la [conception de l’ingestion et du stacking](https://github.com/BerryUIKI/Omera/blob/main/docs/INGESTION_AND_STACKING.md) et les [notes de performance](https://github.com/BerryUIKI/Omera/blob/main/docs/PERFORMANCE.md). Pour l’exploration voisine d’un espace de création, voir ce [dépôt public](https://github.com/BerryUIKI/AI-Studio) et sa [vision produit](https://github.com/BerryUIKI/AI-Studio/blob/main/docs/PRODUCT_VISION.md).

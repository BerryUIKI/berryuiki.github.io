---
title: 'Qui autorise un agent à écrire un fichier ?'
slug: 'cowbot-agent-approval'
date: 2026-12-18
lang: 'fr'
translation: 'cowbot-agent-approval'
demo: 'agent'
description: 'Pourquoi CowBot sépare la préparation d’une modification de son application, et pourquoi validations, worktrees et journaux d’audit répondent à des problèmes différents.'
---

La plupart des démonstrations d’agents s’arrêtent quand un modèle produit une réponse plausible. CowBot part d’une question plus opérationnelle : que doit-il se passer quand l’étape suivante écrit un fichier, exécute une commande ou laisse un agent déléguer du travail à un autre ? Je construis CowBot comme une plateforme open source de collaboration multi-agents, local-first, écrite en Rust. Le plus difficile n’est pas seulement de coordonner plusieurs rôles, mais de garder l’autorité humaine explicite pendant que les agents partagent un espace de travail.

## La frontière des permissions se situe avant l’appel d’outil

CowBot réunit dans un même espace de travail des équipes d’agents basées sur des rôles, des tâches, des canaux et des outils. Un appel d’outil n’est pas autorisé à s’exécuter simplement parce qu’un modèle l’a choisi. Avant l’exécution, l’appel passe par un chemin de politique et de validation qui peut l’approuver, demander l’avis d’une personne ou le refuser.

Le mode `Ask` par défaut approuve automatiquement les appels en lecture seule, demande confirmation pour les opérations à risque faible ou supérieur et refuse les opérations critiques. Des règles d’espace de travail peuvent ajouter des décisions d’autorisation, de question ou de refus. Un évaluateur de modèle optionnel peut relever la prudence, mais il ne peut pas abaisser le plancher déterministe de risque ; les opérations inconnues ou opaques reviennent à un humain. C’est une contrainte délibérée : la frontière de sécurité ne doit pas dépendre entièrement du même modèle que celui qui a proposé l’action.

Le chemin d’audit consigne la source de la décision, la règle correspondante lorsqu’elle existe, l’approbateur, l’heure et les arguments de l’opération. L’audit n’est pas un ajout greffé après coup sur une fenêtre de confirmation. Il fait partie du modèle d’exécution.

## Architecture : un cœur, deux runtimes

```text
Desktop UI / CLI
       |
  cowbot-client
       |-- local workspace ----> Rust core ----> SQLite + event bus
       `-- team workspace -----> cowbot-server -> same services + audit
                                      |
                           tools / approvals / worktrees
```

L’application de bureau exécute un espace de travail local sans serveur. Quand une équipe a besoin d’un état partagé, `cowbot-client` peut basculer vers un serveur auto-hébergé à travers le même modèle de domaine et la même surface d’API. Le serveur n’introduit pas une définition produit distincte de l’espace de travail, de la tâche ou de la validation.

Cette conception à cœur unique a un coût : les modes local et distant sont des ensembles de données indépendants, reliés par l’import et l’export plutôt que par une synchronisation bidirectionnelle. En retour, le comportement local n’est pas une démonstration jetable. Espaces de travail, canaux, tâches, affectations, validations, événements d’audit, conversations et mémoire peuvent partager les mêmes règles de persistance avant même qu’un serveur d’équipe entre en jeu.

## Préparer et appliquer sont deux opérations différentes

Le prototype de validation de ce site montre la plus petite forme utile de cette frontière : un agent peut préparer une modification, mais une personne inspecte la cible avant d’autoriser ou de refuser l’écriture. Refuser laisse le fichier intact. L’interface est une simulation locale, tandis que CowBot transporte la même distinction dans son runtime de tâches.

Cette séparation compte parce que « l’agent a un bon plan » et « l’espace de travail peut maintenant être modifié » ne sont pas la même affirmation. Une personne doit voir ce qui va changer, où cela va changer et quelles preuves ou quels arguments ont produit la proposition. Le système doit aussi avoir un endroit pour consigner que la personne a accepté la responsabilité de cette étape précise.

## Isolation, permission et audit répondent à des questions différentes

CowBot exécute aussi des tâches dans des worktrees de projet, avec branche, diff et action d’abandon. Il est tentant d’y voir un remplacement de la validation. Ce n’en est pas un. Un worktree répond à la question de savoir où atterrit une modification et comment l’isoler ou l’abandonner. Un mode de validation répond à la question de savoir qui est autorisé à effectuer une opération risquée. Un journal d’audit répond à ce qui s’est passé ensuite.

Le dépôt traite ces mécanismes comme orthogonaux. Un worktree sert l’isolation et le travail parallèle ; il n’accorde pas silencieusement de permission. De même, une validation ne rend pas une modification digne d’être conservée. Les équipes ont besoin des deux : une exécution encadrée et un espace de travail récupérable.

## Ce qui est implémenté et ce qui reste borné

Le MVP local et hors ligne de la phase 1 de CowBot est terminé, et le travail d’équipe auto-hébergé de la phase 2 est encore en cours. Le dépôt documente un runtime Rust fonctionnel, une CLI, une application de bureau et un serveur auto-hébergé, avec rôles, invitations, API de collaboration, déploiement Docker et persistance de l’espace de travail.

Plusieurs limites restent explicites :

- L’orchestration actuelle repose sur des agents uniques et des équipes séquentielles ; un manager hiérarchique et une orchestration DAG sont reportés.
- Les outils de l’espace de travail local et les worktrees de projet restent sur la machine qui a ouvert l’espace. Les tours d’agent côté serveur exigent une configuration explicite du modèle serveur.
- Un worktree de tâche démarre sur un checkout nu. Il ne copie pas les fichiers ignorés comme `.env` et n’exécute pas les scripts d’initialisation du projet ; le contrôle de version et la documentation du projet restent donc importants.
- Une barrière de validation borne les appels d’outil qui peuvent s’exécuter. Elle ne prouve pas que la modification proposée est correcte, et les opérations critiques ou opaques demandent une revue humaine attentive.

## Leçon de conception

Un espace de travail d’agents utile doit permettre de répondre facilement à trois questions : qu’est-ce qui va changer, qui l’a autorisé et comment revenir en arrière si le résultat est faux ? L’architecture de CowBot mène à une règle simple : approuver une opération concrète avec un contexte visible, pas une suggestion vague d’un modèle.

[Essayer le prototype de validation](/fr/#demo-agent), consulter le [dépôt CowBot](https://github.com/BerryUIKI/CowBot) et lire l’[architecture](https://github.com/BerryUIKI/CowBot/blob/main/docs/ARCHITECTURE.md), l’[ADR sur le risque et la validation](https://github.com/BerryUIKI/CowBot/blob/main/docs/ADR/0003-risk-classification-and-approval.md) et les [limites actuelles](https://github.com/BerryUIKI/CowBot/blob/main/docs/LIMITATIONS.md).

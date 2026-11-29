# JARVIS

Application web installable en français. Le dépôt contient le client JARVIS et des composants autonomes pour le budget, la mémoire et le routage. Le serveur configuré dans les réglages fournit notamment les routes de dialogue, de synthèse et de transcription, ainsi que les connecteurs. Son code et son mode de déploiement restent à identifier.

## Audit initial et recette

Base auditée `6462b9e57ae68acc004ae642987a12cf441f97de` sur `main`. Le dossier initial contenait une page HTML, un manifeste, un service worker et trois icônes. Le réacteur canvas, la conversation vocale, les cartes de confirmation et l’authentification TAF OPS existaient déjà.

Le cache du service worker se limite désormais aux ressources publiques de l’interface. La mise à jour supprime les anciens caches versionnés de JARVIS. Le dialogue et les actions utilisent une seule tentative sur les mutations pour éviter de renvoyer une action dont le résultat est incertain. La synthèse annule la requête en cours au toucher du micro ou du réacteur et ignore les réponses périmées.

L’audit a aussi relevé le stockage de clés côté navigateur, l’emprunt possible de la clé d’English Co-Pilot et l’import de clés depuis le fragment d’URL. La migration de ces mécanismes dépend du mode d’authentification du serveur. Le diagnostic Claude appelle une route distante dont le coût reste à vérifier avant les essais réels.

## État des quinze modules

| Module | État et recette restante |
| --- | --- |
| 001 D · Signature | Réacteur animé et enveloppe audio existants. Valider le rendu du réacteur, les états et la réduction des animations sur les appareils ciblés. |
| 002 C · Multiplateforme | Application web installable existante et cache corrigé. Tester l’installation et le parcours hors ligne sur Mac, Windows, iPhone et iPad. |
| 003 C · Voix et conduite | Interruption au toucher renforcée et mode conduite à réponses courtes disponible. Tester les vrais périphériques audio et le parcours mains libres à l’arrêt. L’interruption par la voix reste à développer. |
| 004 C · GPT, Claude, Gemini | Diagnostic Claude côté client et noyau de routage testé avec des adaptateurs simulés. Raccorder et tester les trois fournisseurs. |
| 005 D · Mémoire locale | Mémoire textuelle SQLite et import JSON, Markdown ou texte testés localement. Raccorder le serveur, définir le cycle de conservation et identifier l’hôte privé permanent. |
| 006 D · Autonomie | Rappels persistants dans la recette locale. Le client affiche aussi des confirmations d’actions. Vérifier les règles d’autorisation, la traçabilité et la gestion des opérations répétées sur le serveur. |
| 007 C · TAF | Connecteur sortant propriétaire en lecture, testé sur réponses simulées. L’intégration historique côté client préexistait. L’authentification AWS, la couverture complète et les accès réels aux données restent à vérifier. |
| 008 C · Secrétaire exécutif | Le diagnostic distingue désormais les états annoncés par le serveur et les statuts indisponibles. Vérifier Outlook, iCloud, Microsoft To Do et les agendas avec les autorisations appropriées. |
| 009 C · Agents Mac et Windows | Agent local limité aux informations système et à la liste de dossiers configurés. Tester sur Windows et ajouter l’enrôlement et le transport authentifié. |
| 010 C · MCP et API | Registre d’opérations avec contrôle des droits et audit testé. Les transports MCP et REST et le raccordement des services restent à faire. |
| 011 C · Alertes contextuelles | Fil de rappels persistant et règles de priorité et de modes testées, notamment en conduite et de 23 h à 7 h à Paris. La livraison et la lecture synchronisée restent à raccorder. |
| 012 D · Auto-amélioration | Évaluation testée du périmètre, des contrôles, du coût et de la latence. La collecte des mesures et l’application des évolutions restent à intégrer. |
| 013 C · Sécurité adaptative | Cache et réessais des actions corrigés. L’audit des secrets côté client et des permissions serveur reste ouvert. |
| 014 C · Supervision | Plafonds demandés de 20 € par mois pour l’IA et de 2 € pour les premiers tests. Registre SQLite testé en local. Son raccordement au serveur et la mesure des frais réels restent à faire. Dépenses IA engagées pendant cet audit : 0 €. |
| 015 C · Déploiement progressif | Branche dédiée, vérification reproductible et procédure de recette ci-dessous. La mise en service reste à effectuer. |

## Vérifications reproductibles

Depuis la racine du dépôt, avec Node.js :

```sh
sh jarvis/tests/check.sh
```

La suite couvre l’isolation du cache, l’interruption de la synthèse et le dialogue en mode conduite avec des doubles de navigateur. Les tests Python utilisent une véritable base SQLite temporaire pour couvrir le plafond de test, la déduplication persistante, les appels concurrents et la comptabilisation d’un dépassement confirmé.

## Intégration du registre budgétaire

Le module `jarvis/server/budget.py` requiert Python 3.9 ou ultérieur avec les données de fuseau horaire Europe/Paris. L’intégrateur doit utiliser un fichier SQLite persistant sur l’hôte privé, commun à tous les processus du serveur. Appeler `reserve` avant chaque appel facturable avec une estimation maximale validée et un identifiant stable. Un retour `False` indique un doublon. `BudgetExceeded` bloque l’appel. Pour une facture connue, appeler `settle` avec le montant arrondi au centime supérieur. Une charge inconnue reste réservée. Un dépassement confirmé est comptabilisé et signalé au serveur par un retour `False`.

Les appels payants restent à raccorder. Le plafond de test est cumulé et les tests comptent aussi dans le plafond mensuel. Ce module ne calcule aucun tarif fournisseur et ne couvre aucune consommation engagée en dehors du serveur.

## Recette et retour arrière

1. Exécuter la suite sur la révision candidate. Servir le client en HTTPS en recette et vérifier l'installation, le cache hors ligne, la voix et le passage du mode conduite au mode écrit.
2. Sur l'hôte de recette, raccorder le budget à tous les appels payants. Vérifier les confirmations, la journalisation et les permissions de chaque service avec des comptes de recette. Démarrer avec les services payants désactivés.
3. Relever le commit de production et sauvegarder les données du serveur avant chaque lot. Valider un appareil et un compte à la fois.
4. En cas de régression, republier le commit précédent. Utiliser un nouveau numéro de cache si la page ou le service worker est modifié pendant le retour arrière. Conserver la comptabilité des appels déjà engagés.

Aucun composant tiers n’a été ajouté. Avant une réutilisation open source, relever le dépôt, la version, la licence, l’activité de maintenance, les dépendances et les accès aux données. La disponibilité des douze références fournies figure dans [OPEN_SOURCE_AUDIT.md](OPEN_SOURCE_AUDIT.md).

Voir le [point de reprise](PROGRESS.md), l’[architecture](ARCHITECTURE.md) et le [rapport de tests](TEST_REPORT.md).

Voir les [bilans par module et les critères d’avancement](MODULES.md).

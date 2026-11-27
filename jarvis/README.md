# JARVIS

Application web installable en français. Le dépôt contient le client JARVIS. Le serveur configuré dans les réglages fournit notamment les routes de dialogue, de synthèse et de transcription, ainsi que les connecteurs. Son code et son mode de déploiement restent à identifier.

## Audit initial et recette

Base auditée `6462b9e57ae68acc004ae642987a12cf441f97de` sur `main`. Le dossier initial contenait une page HTML, un manifeste, un service worker et trois icônes. Le réacteur canvas, la conversation vocale, les cartes de confirmation et l’authentification TAF OPS existaient déjà.

Le cache du service worker se limite désormais aux ressources publiques de l’interface. La mise à jour supprime les anciens caches versionnés de JARVIS. Le dialogue et les actions utilisent une seule tentative sur les mutations pour éviter de renvoyer une action dont le résultat est incertain. La synthèse annule la requête en cours au toucher du micro ou du réacteur et ignore les réponses périmées.

L’audit a aussi relevé le stockage de clés côté navigateur, l’emprunt possible de la clé d’English Co-Pilot et l’import de clés depuis le fragment d’URL. La migration de ces mécanismes dépend du mode d’authentification du serveur. Le diagnostic Claude appelle une route distante dont le coût reste à vérifier avant les essais réels.

## État des quinze modules

| Module | État et recette restante |
| --- | --- |
| 001 D · Signature | Réacteur animé et enveloppe audio existants. Valider le rendu du réacteur, les états et la réduction des animations sur les appareils ciblés. |
| 002 C · Multiplateforme | Application web installable existante et cache corrigé. Tester l’installation et le parcours hors ligne sur Mac, Windows, iPhone et iPad. |
| 003 C · Voix et conduite | Interruption de la synthèse au toucher renforcée. Tester les vrais périphériques audio, l’interruption à la voix et le parcours mains libres avant tout usage en conduite. |
| 004 C · GPT, Claude, Gemini | Diagnostic Claude côté client. Retrouver le serveur, définir le routage et tester les trois fournisseurs dans le budget autorisé. |
| 005 D · Mémoire locale | Identifier l’hôte privé permanent. Définir la persistance, la restauration et les règles de conservation. |
| 006 D · Autonomie | Le client affiche des confirmations d’actions. Vérifier les règles d’autorisation, la traçabilité et la gestion des opérations répétées sur le serveur. |
| 007 C · TAF | Le client intègre la connexion TAF OPS. Tester avec un compte habilité et inventorier les autres applications autorisées. |
| 008 C · Secrétaire exécutif | Le client affiche l’état Outlook et agenda fourni par le serveur. Vérifier Outlook, iCloud, Microsoft To Do et les agendas avec les autorisations appropriées. |
| 009 C · Agents Mac et Windows | Définir et tester les opérations autorisées sur deux appareils de recette. |
| 010 C · MCP et API | Inventorier les API existantes et leurs permissions. Définir les connecteurs MCP et tester l’isolation des accès. |
| 011 C · Alertes contextuelles | Le suivi de rapports dans l’interface existe. Les alertes contextuelles et la livraison en arrière-plan restent à implémenter. |
| 012 D · Auto-amélioration | Définir le périmètre des changements mineurs, les validations et le retour arrière avant toute activation. |
| 013 C · Sécurité adaptative | Cache et réessais des actions corrigés. L’audit des secrets côté client et des permissions serveur reste ouvert. |
| 014 C · Supervision | Plafonds demandés de 20 € par mois pour l’IA et de 2 € pour les premiers tests. Comptabilisation et blocage côté serveur restent à implémenter. Dépenses IA engagées pendant cet audit : 0 €. |
| 015 C · Déploiement progressif | Branche dédiée et tests de régression. Préparer la recette et le retour arrière avant la mise en service. |

## Vérifications reproductibles

Depuis la racine du dépôt, avec Node.js :

```sh
node --check jarvis/sw.js
node --test jarvis/tests/regressions.test.cjs
git diff --check
```

Les deux tests de régression exécutent le code JavaScript du client dans Node.js avec des doubles de navigateur. Ils couvrent l’isolation du cache et une réponse de synthèse reçue après interruption. Les essais sur navigateur, appareils et services réels restent à faire.

Aucun composant tiers n’a été ajouté. Avant une réutilisation open source, relever le dépôt, la version, la licence, l’activité de maintenance, les dépendances et les accès aux données. La liste des douze projets évoqués n’apparaît pas dans l’historique récupéré.

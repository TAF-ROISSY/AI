# Suivi des modules

Les pourcentages couvrent les critères listés pour chaque lot, à poids égal. Un critère qui exige une recette réelle est compté uniquement après celle-ci.

## JAR-001 · Interface Signature

- Validé localement : réacteur à états, dont rapport en cours, succès, avertissement, échec et hors connexion.
- Codé et vérifié dans le diff : progression issue des rapports, contrôle clavier, mise en page adaptative et option système d’animations réduites.
- Codé et vérifié dans le diff : centre de commande et raccourcis vers les demandes et réglages existants.
- Réalisé : vues d'activité, de budget et d'état de configuration de l'accès dans le centre de commande.
- Restant : recette visuelle et audio sur les appareils cibles.

Avancement de ce lot : **80 % (4/5)**. Les tests automatisés couvrent le choix d'état et le format du solde. Le code du module est terminé. Le dernier critère porte sur la recette visuelle et sonore sur appareils.

## JAR-002 · Multiplateforme

- Réalisé : PWA commune et cache hors ligne.
- Réalisé : orientation libre et interface à deux colonnes en paysage sur écran large.
- Restant : synchronisation inter-appareils des sessions, missions et notifications.
- Restant : gestion des appareils autorisés.
- Restant : recette d'installation et de rotation sur Mac, Windows, iPhone et iPad.

Avancement du lot : **40 % (2/5)**. Le manifeste et le cache sont testés, la disposition paysage reste à vérifier sur appareil.

## JAR-003 · Voix

- Réalisé : interruption de la synthèse au toucher et garde contre les réponses audio tardives.
- Réalisé : mode conduite à réponses courtes et validation différée.
- Réalisé : choix de voix, vitesse et volume persistants.
- Restant : interruption à la voix, duplex et corrections orales.
- Restant : recette avec un vrai micro, la voix serveur et le Bluetooth sur les appareils cibles.

Avancement du lot : **60 % (3/5)**. Tests locaux sur l'interruption au toucher, la conduite et les bornes des réglages.

## JAR-004 · Multi-IA

- Réalisé : routage et basculement sur indisponibilité avec contrôle de l'univers.
- Réalisé : adaptateurs texte GPT, Claude et Gemini avec chargement des clés côté serveur, plafonds de sortie et tarification injectée.
- Réalisé : réservation et rapprochement du coût dans le registre.
- Réalisé : choix du modèle dans le dialogue, comparaison et relecture séquentielle par deux fournisseurs explicitement sélectionnés.
- Restant : vérification des modèles, tarifs et réponses avec des comptes réels.

Avancement du lot : **80 % (4/5)**. Les formats et la collaboration sont testés avec réponses simulées. Références [OpenAI](https://developers.openai.com/api/docs/guides/migrate-to-responses), [Claude](https://platform.claude.com/docs/en/api/beta/messages/create) et [Gemini](https://ai.google.dev/api/generate-content).

## JAR-005 · Mémoire

- Réalisé : mémoire persistante, provenance et séparation par univers.
- Réalisé : recherche textuelle, déduplication et suppression ciblée.
- Réalisé : import et export des notes. Une restauration par réimport a été testée sur un petit lot.
- Réalisé : recherche sémantique via un moteur local, correction versionnée et rapprochement explicite des faits en conflit.
- Restant : sauvegarde chiffrée et recette de restauration de la base complète sur l'hôte privé.

Avancement du lot : **80 % (4/5)**. Test HTTP avec vecteurs simulés. Le moteur Ollama réel reste à vérifier sur l’hôte privé.

## JAR-006 · Missions

- Réalisé : planification, priorité, annulation et suivi local.
- Réalisé : reprise persistante et traitement atomique des rappels.
- Réalisé : rappels périodiques sans rafale après une interruption.
- Restant : moteur d'opérations externes avec approbations et reprise contrôlée.
- Restant : supervision continue sur hôte permanent et rapport nocturne.

Avancement du lot : **60 % (3/5)**. La reprise des missions locales est testée sur SQLite.

## JAR-007 · TAF OPS

- Réalisé : contrôle de l'identité propriétaire et connecteur HTTPS sortant.
- Réalisé : lectures directes des clients, dossiers, factures, devis, recouvrement, prospects, tarifs et métadonnées documentaires.
- Réalisé : espace dossier avec pièces et communications référencées, statistiques, litiges et consignes via les API existantes.
- Restant : lecture des pièces binaires, inventaire des données hors API et opérations métier approuvées.
- Restant : vérification du périmètre complet et des réponses réelles avec les habilitations du propriétaire.

Avancement du lot : **60 % (3/5)**. Les routes sont testées avec un transport simulé.

## JAR-008 · Secrétaire exécutif

- Réalisé : agrégation bornée des rendez-vous, tâches ouvertes et courriels urgents non lus pour le briefing.
- Réalisé : adaptateur Microsoft Graph en lecture pour Outlook, agenda et To Do, avec jeton à configurer.
- Restant : recette CalDAV/IMAP sur compte réel. Les deux adaptateurs iCloud sont codés et leurs formats sont testés localement.
- Réalisé : brouillons, suivi des nouveaux messages Outlook et rappels de calendrier.
- Restant : raccordement du briefing à l'interface, essai des comptes et restitution vocale.

Avancement du lot : **60 % (3/5)**. Les formats et fonctions de suivi sont testés avec des données fictives.

## JAR-009 · Agents Mac et Windows

- Réalisé : capacités locales bornées aux informations système et à des dossiers configurés.
- Réalisé : point d'entrée local exécutable et journal JSON, testé sur Mac.
- Restant : enrôlement, connexion distante authentifiée et révocation.
- Restant : arrêt d'urgence et capacités d'automatisation explicitement autorisées.
- Restant : essais sur Windows et sur le réseau de recette.

Avancement du lot : **40 % (2/5)**.

## JAR-010 · Connecteurs

- Réalisé : registre avec permissions par opération et audit.
- Réalisé : catalogue et lecture des missions à travers le transport REST de recette.
- Réalisé : transport MCP local 2025-11-25 avec lecture des missions.
- Restant : configuration et révocation par connecteur, OAuth et transports complémentaires.
- Restant : intégration authentifiée sur le serveur privé et essais réels.

Avancement du lot : **60 % (3/5)**. Les contrats HTTP et le cycle MCP local sont testés.

## JAR-011 · Alertes

- Réalisé : fil des rappels non lus persistant et accusé de lecture.
- Réalisé : règles contextuelles par priorité, nuit et conduite.
- Réalisé : accès HTTP protégé au même état des alertes dans la recette.
- Restant : notifications push, livraison vocale et notifications sur les appareils.
- Restant : déduplication des événements externes et essai de synchronisation sur plusieurs appareils.

Avancement du lot : **60 % (3/5)**. Le test HTTP couvre le passage de non lu à lu.

## JAR-012 · Auto-amélioration

- Réalisé : évaluation des tests, de la latence, du coût et du périmètre.
- Réalisé : filtre de fichiers exacts pour les propositions de maintenance.
- Restant : collecte et comparaison automatiques des mesures.
- Restant : environnement exécutant et vérifiant les propositions automatiquement.
- Restant : activation et retour arrière en recette, sous validation.

Avancement du lot : **40 % (2/5)**. Les filtres et décisions sont testés localement.

## JAR-013 · Sécurité

- Réalisé : contrôle propriétaire commun par émetteur et identifiant stable, appliqué au connecteur TAF OPS.
- Réalisé : permissions et audit par opération, cache borné côté interface.
- Restant : authentification forte, validation des jetons et révocation sur le serveur privé.
- Restant : stockage chiffré et coffre de secrets raccordés.
- Restant : audit des routes réelles et tests d'isolation sur l'hôte privé.

Avancement du lot : **40 % (2/5)**. Le contrôle suppose des attributs de session déjà vérifiés.

## JAR-014 · Administration et budget

- Réalisé : réserve atomique, déduplication et plafonds de 20 € par mois et 2 € cumulés pour les essais.
- Réalisé : suivi des montants réservés et comptabilisés.
- Réalisé : lecture des plafonds et du solde depuis l'API de recette.
- Restant : tableau complet, ventilation par connecteur et tableau complet. Le détail par modèle et mission locale ainsi que les alertes par seuil sont disponibles.
- Restant : couverture de tous les appels réels et supervision de l'hôte.

Avancement du lot : **80 % (4/5)**. Aucun appel payant utilisé pour la recette.

## JAR-015 · Déploiement progressif

- Réalisé : branche dédiée et recette HTTP locale sans dépendance payante.
- Réalisé : vérification reproductible et workflow GitHub de test sans étape de déploiement.
- Réalisé : critères de mise en service et procédure de retour arrière documentés.
- Restant : préproduction privée reproductible avec sauvegardes et exercice de restauration.
- Restant : recette réelle, validation du propriétaire et mise en production autorisée.

Avancement du lot : **60 % (3/5)**. La suite est verte en local. Vérifier séparément l'exécution GitHub.

## Vérifications du deuxième passage

Les résultats codés mais insuffisants pour clôturer un critère sont détaillés ci-dessous.

| Module | Résultat du lot |
|---|---|
| 002 | Conversations SQLite avec reprise après redémarrage et consultation authentifiée. |
| 003 | Sous-titres indépendants de l’animation du réacteur. |
| 004 | Routage connecté à une commande explicite et au plafond de test de la recette locale. |
| 005 | Révisions de notes et suppression de leur historique par univers. |
| 006 | Approbations persistantes avec prise en charge atomique et état incertain sans réessai automatique. |
| 007 | Lecture des pièces sur un hôte de stockage préconfiguré, via l’API existante, sans transmission du jeton TAF au stockage. |
| 009 | Enrôlement, expiration et révocation des appareils. Le transport distant reste à intégrer. |
| 011 | Déduplication des alertes externes avec conservation de l’état de lecture. |
| 012 | Empreinte de l’artefact liée au contrôle de revue. |
| 013 | Extraction des attributs propriétaire et du périmètre depuis le contexte JWT de la passerelle. La configuration réelle reste à faire. |
| 014 | Indicateurs de seuil et affichage dans l’interface. |
| 015 | Copie complète et restauration SQLite vérifiées en local. |

Références d’intégration : [Microsoft Graph](https://learn.microsoft.com/en-us/graph/api/user-list-messages?view=graph-rest-1.0), [MCP](https://ruby.sdk.modelcontextprotocol.io/client/lifecycle/) et [autorisation JWT AWS](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html).

## Troisième passage

| Module | Code et validation de ce passage |
|---|---|
| 001–002 | Reprise des fils récents depuis le centre de commande. Test du classement par dernière activité. |
| 003 | Relecture facultative des dictées en mode écrit. Test du maintien du comportement en conduite. |
| 004 | Comparaison de deux fournisseurs explicites avec limite budgétaire. Test sur fournisseurs simulés. |
| 005 | Correction versionnée depuis le dialogue local. Test HTTP. |
| 006 | Rapprochement manuel des actions incertaines, sans réessai. Test du refus de rejouer la même action. |
| 007 | Historique du grand livre et tranches de retard sur les API existantes. Tests simulés. |
| 008 | Briefing assemblé à partir des lectures Microsoft, avec indication de couverture partielle. Tests simulés. |
| 009 | Arrêt d'urgence persistant et ré-enrôlement. Test après redémarrage. |
| 010 | Désactivation et audit de l'outil MCP. Test du refus d'appel direct. |
| 011 | Rapport entre 23 h et 7 h en heure de Paris. Test des bornes. |
| 012 | Mesure du 95e percentile de latence et du coût d'un lot. Tests du calcul et des entrées invalides. |
| 013 | Rejet des en-têtes Host hors boucle locale. Test HTTP. |
| 014 | Détail des montants confirmés et réservés par modèle. Test de compatibilité SQLite. |
| 015 | Paquet de recette à partir d'une révision Git, avec empreinte SHA-256. |

Les critères d'avancement restent à 41 sur 75. Le troisième passage ferme une partie des travaux à l'intérieur des critères encore ouverts. La recette visuelle, les comptes et appareils réels et l'hôte privé restent à vérifier.

## Recettes locales supplémentaires

| Module | Vérifié sur ce lot | Critère restant |
|---|---|---|
| 004 | Comparaison explicite via le dialogue avec deux fournisseurs simulés. | Appels réels, tarifs et collaboration entre modèles. |
| 005 | Recherche par similarité avec vecteurs simulés et séparation des espaces. | Choix, raccordement et évaluation du moteur local d’embeddings et restauration sur l’hôte privé. |
| 006 | Le dialogue propose un rappel. Seule la confirmation authentifiée l’enregistre. Un deuxième appel est refusé. | Approbation et rapprochement des opérations externes. |
| 008 | En-têtes de messages iCloud non lus, avec une boîte simulée ouverte en lecture seule. | Calendrier iCloud, brouillons et test du compte réel. |
| 010 | Lancement d’un processus MCP local, initialisation et lecture des missions via son entrée et sa sortie standard. | Interopérabilité avec le client visé et configuration par compte. |
| 014 | Charges et réservations par modèle, mission et connecteur IA. Alertes budgétaires dans le fil privé. | Rapprochement avec les relevés fournisseurs et supervision de l’hôte. |

La grille demeure à 41 critères sur 75. L'autorisation de production est distincte de ces essais. Les paramètres [iCloud Mail](https://support.apple.com/en-us/102525) sont documentés par Apple.

## Fil d’alertes et exercice de retour arrière

- **JAR-011 · 60 % (3/5)** : le centre de commande charge les alertes non lues et permet de les marquer comme lues. Le test HTTP couvre l'autorisation, la répétition sans effet supplémentaire et la disparition du fil non lu. La livraison push et vocale et la recette inter-appareils restent ouvertes.
- **JAR-015 · 60 % (3/5)** : le retour arrière vérifie l'empreinte du paquet, extrait la révision dans un dossier neuf et restaure la base SQLite. Exercé avec le vrai commit `7806cd8` et une base fictive. Préproduction et restauration sur l'hôte privé restent ouvertes.

Les pourcentages de la grille principale sont inchangés.

## Recette de diagnostic d’appareil

**JAR-009 · 40 % (2/5).** Enrôlement propriétaire, diagnostic de l’agent et arrêt d’urgence sont raccordés en HTTP local. Le test lance un vrai processus agent, puis vérifie le refus de son jeton après l’arrêt. L’état est consultable dans le centre de commande. Le transport distant sécurisé, les capacités d’automatisation autorisées et la recette Windows restent ouverts. La grille globale reste à 41 critères sur 75.

## Alertes navigateur et sécurité des réglages

- **JAR-011 · 60 % (3/5)** : notifications système facultatives pour les alertes urgentes quand l'application est ouverte. Le message système est générique, silencieux et dédupliqué par serveur dans le navigateur. Les heures de nuit et la conduite suspendent l'envoi. Les tests automatisés couvrent la politique de sélection. Le push avec l'application fermée et la recette réelle sur appareils restent à faire.
- **JAR-013 · 40 % (2/5)** : les destinations sont limitées à HTTPS ou au serveur HTTP de boucle locale. Les appels API refusent les redirections. Le partage des données personnelles requiert un choix explicite et la clé d'English Co-Pilot n'est plus utilisée automatiquement. Le contrôle propriétaire sur l'hôte privé reste à vérifier.

La recette Chrome automatisée est incluse dans `tests/check-browser.cjs` et a réussi sur Mac avec deux tailles simulées. Le module **JAR-001 reste à 80 %**, la recette multi-appareils et audio restant ouverte. Le total reste à 41 critères sur 75 selon la grille, malgré la validation de ce parcours intermédiaire.

## Interruption vocale et transports privés

- **JAR-003 · 60 % (3/5)**. L’interruption par détection de voix est codée en option dans la conversation mains libres. La recette simule le microphone et vérifie le passage de la lecture à l’écoute avec les premiers échantillons. Les essais micro et casque, l’écho réel, Bluetooth et le duplex en production restent à faire.
- **JAR-009 · 40 % (2/5)**. L’envoi du diagnostic accepte une destination distante HTTPS explicite, sans redirection ni relais proxy implicite. La route en recette reste locale. Il reste le raccordement distant et la recette Windows.
- **JAR-011 · 60 % (3/5)**. Le navigateur sait s’abonner à un serveur configuré, et le service worker sait afficher le signal générique, même sans page active. Le stockage et la politique de remise sont testés sur un transport simulé. Le transport de livraison chiffré optionnel est codé. Un test hors réseau vérifie son chiffrement et le refus des redirections. L’intégrateur doit configurer les clés VAPID et effectuer un essai avec l’application fermée sur un appareil réel. [Spécification Push API](https://www.w3.org/TR/push-api/Overview.html)

## Intégrations de recette sans AWS

- **JAR-004** : démarrage optionnel des adaptateurs GPT, Claude et Gemini par configuration privée. Le dialogue sait demander une comparaison ou la relecture par un deuxième fournisseur. Aucun tarif ni secret réel fourni. Le dernier critère attend la vérification sur comptes réels.
- **JAR-008** : briefing déclenchable depuis le dialogue, et brouillon local à relire. Les lectures Microsoft et iCloud restent à valider avec des comptes autorisés. Calendrier iCloud et suivi des réponses restent à faire.
- **JAR-009** : parcours authentifié de demande, retrait unique et retour du diagnostic par l’agent. Vérifications natives Mac et Windows sur GitHub. Pilotage distant et recette sur les appareils du propriétaire restent ouverts.
- **JAR-012** : comparaison d’un rapport de recette candidat à une référence sur les mêmes scénarios, en contrôlant le périmètre et l’empreinte. Collecte automatique des mesures et activation restent ouvertes.
- **JAR-013** : sessions de recette de 15 minutes, révocables et stockées sous forme d’empreinte. La mise en service sur l’hôte privé reste distincte.

Grille mise à jour : **42 critères sur 75**, soit **56 %**. Les validations externes restent à comptabiliser lors de la recette.


## Calendrier et suivi exécutif

Le connecteur CalDAV est lié à une collection iCloud configurée et utilise un analyseur iCalendar optionnel. La recette inclut les événements à heure fixe, les journées entières, l’exclusion des événements annulés et la demande d’expansion des récurrences. Le briefing reste indépendant des modèles IA. Outlook vérifie les réponses à un fil choisi et crée une seule alerte par échéance. Les rendez-vous Microsoft et iCloud alimentent le fil local trente minutes avant leur début, avec déduplication.

Grille mise à jour : **43 critères sur 75**, soit **57 %**. Il reste à valider l’authentification, les formats réels des comptes et la restitution vocale. [CalDAV](https://www.rfc-editor.org/info/rfc4791/) · [Microsoft Graph](https://learn.microsoft.com/en-us/graph/api/resources/message?view=graph-rest-1.0)


## Mémoire par sens et alertes vocales

- **JAR-005 · 80 % (4/5)** : recherche par sens accessible depuis le centre de commande et le dialogue. Le serveur interroge uniquement l'adresse de boucle locale et demande des lots de seize textes. L'arbitrage des faits contradictoires est explicite et isolé par univers. La recette HTTP utilise un moteur simulé. Le modèle réel et la sauvegarde chiffrée sur l'hôte privé restent à vérifier.
- **JAR-011 · 60 % (3/5)** : annonce générique facultative avec une voix locale française en mode vocal au premier plan. La conduite, la nuit et un dialogue actif empêchent l'annonce. Le test vérifie la politique de sélection. La recette avec périphérique audio réel et la remise push entre appareils restent à faire.

Grille mise à jour : **44 critères sur 75**, soit **59 %**. [API Ollama](https://docs.ollama.com/api/embed) · [Désactivation du cloud Ollama](https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features)

## Plafonds fournisseurs et ventilation des coûts

**JAR-014 · 80 % (4/5).** Le centre de commande présente les charges confirmées et les réservations par modèle, espace, type d’usage, mission locale et connecteur IA. Les tentatives incertaines restent réservées sur le connecteur d’origine lorsque le routeur se replie sur un autre. Le fil privé signale les seuils des budgets mensuel, d’essais et par fournisseur. Le rapprochement avec les relevés des comptes réels et la supervision de l’hôte restent ouverts.

Grille mise à jour : **45 critères sur 75**, soit **60 %**.

**Rapprochement JAR-014.** La commande locale compare un relevé mensuel normalisé au registre SQLite en lecture seule et signale les différences, les réservations en attente et les relevés manquants. Le test utilise un relevé fictif. La supervision de l’hôte et le contrôle sur des relevés réels restent à valider. La grille reste à 45 sur 75.

**Supervision JAR-014.** Le diagnostic local vérifie SQLite, l’espace disque, le service de boucle locale et les dépendances facultatives sélectionnées. Le résultat est exploitable par un superviseur. Le déclenchement périodique sur l’hôte permanent et le rapprochement sur relevés réels restent à valider. La grille reste à 45 sur 75.

**Surveillance périodique JAR-014.** Le diagnostic peut publier ses transitions dans le fil privé et conserve l’état entre deux exécutions. Le guide de reprise décrit son déclenchement par un superviseur externe au service HTTP. Ce déclenchement reste à activer et à valider sur l’hôte permanent, et le rapprochement reste à éprouver sur les relevés réels.

**Installation de la surveillance JAR-014.** Les unités systemd livrées planifient le diagnostic indépendamment du processus HTTP et conservent le rapport dans le journal système. Le guide de reprise indique les valeurs à adapter et la séquence de validation. L’installation sur l’hôte permanent reste à faire.

**JAR-015 · Exercice de retour arrière automatisé.** La recette Linux vérifie une vraie archive Git et une sauvegarde SQLite créée pendant que le serveur répond. Elle relance le code restauré dans un processus distinct et vérifie l’isolement des données par HTTP. La préproduction privée, la restauration à partir de la révision précédemment déployée et la validation propriétaire restent ouvertes. La grille reste à 45 sur 75.

**JAR-001 · Recette Signature.** Chrome sur Mac vérifie désormais le dessin et l’animation du canvas, le mouvement réduit, la perte de connexion, la progression d’une mission simulée, la lecture WAV et les sous-titres. Le navigateur automatisé coupe la sortie audio. La recette visuelle et sonore sur appareils cibles reste à faire. JAR-001 reste à 80 % et la grille à 45 sur 75.

**JAR-002 · Missions partagées.** Le centre de commande lit les missions sur le serveur autorisé, avec leur état et leur référence. La liste se réactualise tant qu’elle reste visible et revient à jour au retour de la connexion. La recette HTTP consulte depuis une deuxième session une mission créée par la première et vérifie le refus sans authentification. La synchronisation complète et la recette sur plusieurs appareils restent à valider.

Le fil d’alertes ouvert se rafraîchit également au retour de la connexion ou de l’onglet et toutes les quinze secondes en premier plan. La mise à jour conserve le contrôle de lecture pendant son utilisation. La recette Chrome vérifie l’arrivée d’une alerte ajoutée via une autre requête HTTP.

Après sélection d’un fil serveur, son historique ouvert dans le centre de commande se rafraîchit lui aussi en premier plan. Une réponse arrivée après un changement de conversation n’est pas appliquée au nouveau fil. Le test Chrome ajoute un tour au même fil par une deuxième requête HTTP et vérifie que l’historique le retrouve.

**JAR-002 et JAR-009 · Révocation individuelle.** Le propriétaire peut retirer un agent depuis le centre de commande. La recette HTTP refuse une révocation sans autorisation, bloque ensuite le jeton de l’agent ciblé et laisse fonctionner le deuxième agent jusqu’à l’arrêt d’urgence. Le transport distant et la validation sur les appareils réels restent ouverts.

**JAR-002 et JAR-009 · Enrôlement propriétaire.** Le centre de commande crée un jeton d’agent, l’affiche une fois et l’efface à la demande ou à la fermeture. Le navigateur ne le conserve pas dans son stockage local. Les lectures de supervision utilisent uniquement l’accès JARVIS. La recette Chrome couvre l’enrôlement puis la révocation.

**JAR-005 · Sauvegarde chiffrée.** La commande locale crée une copie SQLite authentifiée et la restaure vers un nouveau fichier. Le test vérifie la récupération d’une note et le rejet d’une mauvaise clé, d’une archive modifiée et d’un chemin de sortie existant. La gestion de la clé de secours et la recette de restauration sur l’hôte privé restent à valider.

**JAR-008 · Briefing exécutif.** Le bouton du centre de commande déclenche directement le briefing et présente la réponse dans le dialogue, avec lecture à la demande ou en mode vocal. La recette Chrome valide le parcours et la lecture WAV sur une réponse locale. La vérification Outlook, iCloud et To Do sur les comptes réels reste à effectuer.

**JAR-006 · Suivi des approbations.** L’API réservée au propriétaire liste les actions non résolues sans exposer leur contenu. Un résultat incertain peut être rapproché avec une référence vérifiée. Le test HTTP vérifie l’accès, le refus d’un deuxième rapprochement et l’absence de réexécution. Les opérations externes réelles et la récupération après arrêt brutal restent ouvertes.

**JAR-006 · Arrêt brutal.** La commande de reprise marque une action interrompue comme incertaine après confirmation de l’arrêt de son processus. La recette tue un processus de test au milieu du parcours, vérifie la récupération et confirme qu’aucune seconde exécution n’est déclenchée. Le raccordement des opérations externes réelles reste ouvert.

**JAR-006 et JAR-008 · Écriture Microsoft To Do.** Une option explicite active la proposition de tâches pour une liste configurée. L’appel externe est exécuté une seule fois après approbation propriétaire. La recette HTTP utilise l’adaptateur Microsoft avec transport simulé et vérifie la destination, le refus sans autorisation et l’absence de doublon. Le compte Microsoft réel reste à valider.

**JAR-006 · Suivi dans le centre de commande.** Le panneau liste les actions non résolues et permet de consigner le résultat d’une action incertaine avec une référence. La recette Chrome vérifie le formulaire sur une réponse simulée. La recette HTTP distincte vérifie la persistance et l’absence de réexécution.

**JAR-006 · Reprise des approbations.** Le propriétaire peut rouvrir une demande en attente depuis le centre de commande. Le serveur ne renvoie que le résumé nécessaire et l’expiration. Le test Chrome reprend puis refuse une demande créée par un autre client HTTP. La recette HTTP vérifie également l’accès propriétaire et le retrait des détails après traitement.

**JAR-006 et JAR-011 · Bilan nocturne.** Une commande publie dans le fil privé le nombre d’alertes de la dernière nuit terminée. Les unités systemd déclenchent le bilan à 7 h, heure de Paris. Les tests vérifient le changement d’heure et la déduplication. L’activation planifiée sur l’hôte privé reste à valider.

**JAR-010 · Révocation persistante du connecteur de missions.** L’API réservée au propriétaire peut suspendre ou réactiver la lecture par connecteur. Le registre REST et la session MCP relisent le même réglage SQLite avant chaque appel. Les tests vérifient le refus sans autorisation, la disparition du catalogue, le refus d’un appel direct et le maintien de la restriction de démarrage. Les permissions par compte et le serveur privé restent à intégrer.

**JAR-010 · Commande propriétaire.** Le centre de commande lit et modifie l’état persistant du connecteur de missions. Chrome vérifie la suspension et la réactivation avec le serveur HTTP local. La configuration par compte et l’intégration sur le serveur privé restent ouvertes.

**JAR-010 et JAR-013 · Jetons REST à portée limitée.** Une clé propriétaire peut créer un jeton temporaire et révocable, limité au catalogue de connecteurs et à la lecture des missions. Le client ne reçoit pas la clé propriétaire. Les tests vérifient le refus des routes privées, la révocation et l’isolation des jetons lors d’un retour à l’ancien registre. L’authentification de l’hôte privé et la configuration par compte restent ouvertes.

**JAR-010 et JAR-013 · Gestion des accès REST.** Le propriétaire peut lister les références des jetons limités actifs et retirer un accès par référence, sans récupérer le secret. La recette vérifie qu’un client limité ne voit pas la liste et que son jeton est refusé après révocation.

**JAR-012 · Collecte de mesures.** Un collecteur archive la révision Git, relance cette archive avec des données fictives et mesure trois parcours HTTP locaux. Le rapport contient l’empreinte et la liste des fichiers modifiés et peut alimenter la comparaison de recette. L’exécution isolée des propositions et l’activation sous validation restent ouvertes.

**JAR-012 · Mesures indépendantes.** Le collecteur de confiance garde les mesures et la décision hors du processus candidat. Il démarre le serveur de l’archive avec une clé fictive et vérifie lui-même les réponses de boucle locale. Les trois parcours ont réussi avec l’archive réelle. L’isolation système des propositions non approuvées reste ouverte.

**JAR-012 · Sélection et retour arrière en recette.** La préparation exige l’empreinte approuvée et un rapport de revue admissible. La sélection change atomiquement le lien de recette et refuse une décision basée sur une version active périmée. Le test bascule entre deux copies et retrouve la base précédente. Le raccordement au démarrage du service de préproduction et la recette sur l’hôte privé restent ouverts.

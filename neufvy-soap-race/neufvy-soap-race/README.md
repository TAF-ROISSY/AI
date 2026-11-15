# Neufvy Soap Race — V14.3-AUDIT

## Plateformes et limites de cette version

- **macOS** : double-cliquer `LANCER_MAC.command` (Node.js 20+ requis, éventuellement autoriser l'exécution du script dans macOS).
- **Windows** : double-cliquer `LANCER_WINDOWS.bat` (Node.js 20+ requis).
- **Linux** : `./LANCER_LINUX.sh`.
- **iPhone/iPad et Android** : interface web responsive avec manifeste PWA et cache de l'interface ; **pas d'application native signée**, ni d'accès direct au serveur local de l'ordinateur depuis le téléphone. Pour y accéder depuis les mobiles, un déploiement HTTPS avec authentification réelle est indispensable.
- Le cache PWA ne rend **pas** l'API ni le chronométrage utilisables hors ligne. Les opérations métier restent indisponibles sans serveur.
- Sauvegarde/export JSON et restauration des données de démonstration depuis le menu « Sauvegardes ».

## Démarrer (Windows, Mac, Linux)

Pré-requis : **Node.js 20 ou supérieur**. Aucune bibliothèque externe à installer.

1. Décompresser le ZIP.
2. Ouvrir un terminal dans le dossier `neufvy-soap-race`.
3. Lancer `npm start` (ou `node server.js`).
4. Ouvrir **http://127.0.0.1:4173** dans un navigateur.
5. Pour lancer les tests : `npm test`.

Les données de démonstration sont conservées dans `data/demo.json` à la première modification.

## Fonctionnalités réellement présentes

- Interface responsive française avec navigation vers **18 modules**.
- Création, modification de statut, consultation et persistance locale des fiches de chaque module.
- Tableau de bord organisation avec indicateurs.
- Maquette de portail participants.
- PC COURSE interactif de **simulation** : ouverture/arrêt de piste, confirmation physique de piste libre, couverture des postes critiques, vérification déclarative des deux stations et du secours, contrôles par passage, autorisation unique, départ et arrivée manuels, temps provisoire, registre des incidents.
- Contrôles côté serveur des rôles de démonstration, blocages et états de piste.
- Journal d'audit de démonstration.
- Classements provisoires selon meilleur temps, somme ou moyenne ; correction motivée et historisée, DNF/DSQ, validation humaine et verrouillage du classement officiel (simulation).
- Protection contre plusieurs autorisations de départ simultanément en attente.
- Restrictions supplémentaires de modification des fiches sensibles selon le rôle simulé.
- **15 tests automatisés** des principaux invariants de sécurité et de classement.

## Ce qui n'est PAS encore réalisé

**Ce logiciel est un socle/prototype exécutable, pas l'application complète homologuée.** Il ne faut pas l'utiliser pour une course réelle, ni l'exposer à Internet.

Les 18 modules sont accessibles, mais beaucoup utilisent encore des **fiches génériques** et non leurs workflows spécialisés complets. Les exigences suivantes restent notamment à développer, intégrer, auditer et tester :

- Authentification réelle, MFA, gestion de sessions, délégations, RBAC complet et protection des données.
- Gestion complète des inscriptions, des mineurs, des documents et des signatures.
- Vrais flux de paiement, facturation, rapprochements bancaires et subventions.
- Chronométrage de course officiel : deux stations physiques indépendantes, référence temporelle commune vérifiée, horloges et matériel de secours, journal hors ligne, rapprochement et validation humaine des résultats.
- Mode hors ligne synchronisé, PWA installable complète, sécurité réseau, sauvegardes et reprise.
- Gestion détaillée des bénévoles, de la piste, des secours, des stands, du public, des sponsors et de la communication.
- IA, OCR, automatisations, envoi réel d'e-mails et connecteurs cloud.
- Infrastructure AWS, supervision, tests de charge, accessibilité WCAG, audits RGPD et sécurité.
- Validation réglementaire et opérationnelle par les autorités et responsables compétents.

Le sélecteur de rôle est une **simulation de démonstration**, et le jeton `demo-local` est public : ce n'est pas un système d'authentification. Les horodatages du serveur local ne sont **pas** un chronométrage officiel. Le journal d'audit est modifiable par l'administrateur du poste.

## Référentiel préservé

V14.3-AUDIT : **141 décisions fonctionnelles + 6 arbitrages = 147 références**, sous-modèles **A à T**, 18 modules. Le présent prototype ne modifie pas ces exigences. Les communications externes aux participants sont prévues **exclusivement par e-mail** : aucun SMS ou push n'est intégré.

## Déploiement

Le serveur écoute volontairement uniquement `127.0.0.1`. Aucune connexion AWS ni aucun service externe n'est configuré. Un déploiement réel exige une nouvelle phase de sécurisation et de recette.

## Itération 3 — Bénévoles et postes critiques

- M05 propose désormais une interface métier de création des postes critiques, affectation des bénévoles et vérification de présence/qualification.
- La couverture est calculée depuis les affectations ; une affectation seule ne suffit pas.
- Lorsqu’un poste critique n’est plus couvert, la piste est fermée automatiquement en simulation.
- L’ancien bouton de confirmation manuelle de couverture est refusé dès qu’un poste est configuré.
- Les validations restent fondées sur des rôles simulés et ne prouvent aucune présence réelle sur site.
- Les fonctionnalités hors ligne, l’authentification et le chronométrage physique restent non implémentés.

## Itération 4 — incidents de course

- M15 : déclaration et suivi des incidents INFO / MINEUR / MAJEUR / CRITIQUE.
- Fermeture automatique simulée de la piste pour les incidents majeurs et critiques.
- Résolution motivée par direction ou sécurité, sans réouverture automatique.
- Vérification des incidents ouverts avant autorisation et départ.
- Perte de fiabilité déclarée du chronométrage : fermeture simulée de la piste.
- 18 tests automatisés (`npm test`).

**Sécurité :** démonstration locale non homologuée. Le choix du rôle dans l'interface n'est pas une authentification. Ne pas utiliser pour autoriser un départ réel.

## Itération 5 — Suivi structuré des 18 modules
- Nouvelle entrée **Dossiers des 18 modules** dans la navigation, formulaires métier spécifiques (champs texte) pour M01 à M18.
- Historique des changements d'état avec motif obligatoire, contrôles de transition et synthèse des dossiers terminés/bloqués.
- Trois nouveaux tests automatisés (21 au total).
- IMPORTANT : ces dossiers constituent un **suivi de démonstration** et ne réalisent pas les intégrations de production, contrôles réglementaires, transactions financières, signatures, paiements, authentification réelle, ni la synchronisation entre appareils. Les rôles restent simulés et le jeton est public dans le client. Ne pas exposer ce serveur sur Internet ni saisir de données personnelles réelles.

## Itération 6 — Authentification locale facultative
- Ajout de comptes locaux avec mots de passe hachés par scrypt, sessions temporaires de 8 heures, déconnexion et limitation des tentatives infructueuses.
- En mode sécurisé, le rôle est fixé côté serveur par le compte et le sélecteur de rôles de démonstration est désactivé.
- **Activation facultative pour tests locaux uniquement :** définir `NSR_USERS_FILE` vers un chemin de fichier utilisateurs, puis créer un compte avec `node create-user.js admin direction` dans un terminal interactif, et lancer `npm start` avec la même variable d'environnement.
- Ne pas utiliser le mode sécurisé comme preuve de sécurité de production : pas de MFA, pas de TLS intégré, sessions en mémoire, pas de stockage transactionnel ni d'audit inviolable. Ne pas exposer sur Internet.
- Mode démonstration conservé par défaut pour compatibilité des essais précédents.

## Itération 7 — inscriptions administratives

- Écran « Inscriptions vérifiables » avec équipe, véhicule, pilote, e-mail, catégorie et responsable légal si mineur.
- API de création, référence de pièces, contrôle par la direction, et transitions de statut auditées.
- Validation administrative refusée si identité, assurance, décharge et, pour un mineur, autorisation parentale ne sont pas vérifiées.
- **Limites :** les références documentaires ne sont pas des fichiers téléchargés, les vérifications sont déclaratives, et le statut VERIFIE ne vaut jamais autorisation de départ. Le mode démonstration ne convient pas à des données personnelles réelles.

## Itération 8 — Diagnostic de préparation (démonstration)
- Nouveau module `readiness.js` : diagnostic en lecture seule et blocage par défaut.
- Nouvelle route authentifiée `GET /api/readiness` (roles direction, securite, organisation, depart, arrivee).
- La réponse `realRaceApproved` reste toujours `false` : aucune validation de sécurité réelle.
- Tests : `npm test` (34 réussites).
- Publication GitHub partielle : ce ZIP est la référence exécutable de cette itération ; la synchronisation complète du dépôt reste à effectuer.

## V15 — Corrections de chronométrage (prototype)
Le module `phase3-corrections.js` conserve les observations d'origine et ajoute un registre append-only de propositions et décisions. Endpoints authentifiés : `GET /api/phase3/corrections`, `POST /api/phase3/correction/propose`, `POST /api/phase3/correction/decide`. Les corrections ne rendent **jamais** les temps officiels ni la course sûre. Les temps corrigés sont consultables par la fonction `effective()` mais ne sont **pas encore intégrés** au calcul des classements ni au rapprochement principal ; cette intégration exige une revue métier et de sécurité. L'indépendance de validation repose actuellement sur les rôles, pas sur des identités personnelles distinctes : à renforcer avant production.

## V20 — Revue des brouillons hors ligne

Ouvrir `/revue-hors-ligne.html` sur le serveur local. Saisir le jeton d'accès en mémoire de page et choisir le mode correspondant. En mode démonstration, seul le rôle `direction` peut accepter pour examen ou rejeter un brouillon, avec motif obligatoire. Le rôle `securite` peut consulter. Le mode démonstration n'est pas adapté à une exposition Internet ; utiliser des sessions authentifiées pour les essais sécurisés.

Cette page ne synchronise pas automatiquement les observations, ne crée pas de temps officiels et n'autorise jamais un départ. Les tests de sécurité et de chronométrage matériel restent à effectuer avant toute utilisation opérationnelle.

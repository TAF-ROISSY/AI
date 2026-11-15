# ÉTAT RÉEL — Neufvy Soap Race V45

Document d'audit établi en lisant et en exécutant le code, pas les README. Il distingue ce qui est
**fait et vérifié**, **partiel**, et **non fait**. Rien ici ne vaut homologation, validation terrain
ou autorisation réglementaire. **L'application ne doit pas piloter une course réelle en l'état.**

## 1. Constats sur la V44 reçue

| # | Constat | Gravité | Traitement V45 |
|---|---------|---------|----------------|
| 1 | `server.js` contenait une erreur de syntaxe (parenthèse manquante sur `/api/radio/poll`) : **`npm start` ne démarrait pas**. Les 229 tests passaient parce qu'aucun ne chargeait le serveur. | Bloquant | Corrigé ; un test d'intégration démarre désormais le vrai serveur. |
| 2 | Le rôle bénévole (`checkpoint`) pouvait lire `/api/state` (base entière : journal, inscriptions, autres secteurs) et écrire des fiches, événements et dossiers. | Élevée | Liste blanche de routes côté serveur pour ce rôle ; tout le reste répond 403. |
| 3 | `/api/state` livrait à tous les rôles le journal d'audit, les inscriptions et le portail public (données personnelles, mineurs). | Élevée | Journal, inscriptions, portail public, registres phase 2 réservés à direction/organisation. |
| 4 | `/live.html` chargeait `/live-reliability.js`, absent de la liste des fichiers servis : l'écran spectateurs ne pouvait pas fonctionner. | Élevée | Fichier servi ; écran vérifié en navigateur. |
| 5 | Le dossier `data/` n'était pas créé : la première écriture échouait. | Élevée | Création automatique. |
| 6 | Les trois stations manuelles n'étaient reliées ni au départ réel, ni au classement, ni au LIVE ; il fallait deux appuis (PC puis station) ; l'intermédiaire n'était soumis à aucun contrôle d'ordre ; la référence de temps serveur était déclarée par le client ; la synchronisation était ponctuelle, par rôle et non par appareil. | Élevée (fonctionnelle) | Chaîne unifiée, voir §3. |
| 7 | Le journal d'audit était un tableau tronqué à 5000 entrées dans le fichier de données, réinscriptible, effaçable par `reset` et `import`, y compris en mode sécurisé. | Élevée | Journal en ajout seul chaîné par empreintes ; `reset`/`import` interdits en mode sécurisé. |
| 8 | `reset` laissait une base incomplète (`/api/phase2` plantait ensuite). | Moyenne | Structures reconstruites après réinitialisation. |
| 9 | Module et route capteurs (`hardware-timing.js`, `/api/timing/hardware`) encore actifs, contraires à la décision « aucune cellule ». | Moyenne | Route retirée (410), module déplacé dans `legacy/`, non chargé par le serveur. |
| 10 | Radio collective : négociation WebRTC à chaque prise de parole (1 à 3 s de mots perdus avec la signalisation par interrogation), bail de 12 s non renouvelé, liaison détruite à la moindre coupure, relais imposé donc aucun essai possible sans TURN, jeton de session à coller à la main. | Élevée (fonctionnelle) | Maillage persistant, voir §4. |
| 11 | `'use strict'` placé après les `require` : sans effet. Refus d'habilitation renvoyés en 400. | Faible | Corrigé (403 pour les refus d'habilitation). |
| 12 | Une partie des tests vérifie la présence de texte dans les sources (`assert.match(source, …)`), pas un comportement. | Méthode | Conservés ; complétés par des tests de comportement et d'intégration. |
| 13 | Pages opérateur : saisie manuelle d'un jeton de session, sans écran de connexion. | Moyenne | Connexion identifiant/mot de passe sur station, radio, PC COURSE, bénévole. |

## 2. Inventaire

- **Serveur** : `server.js` (HTTP natif Node ≥ 20, aucune dépendance), écoute `127.0.0.1` uniquement,
  environ 75 chemins d'API et 22 actions de course (`/api/action/*`).
- **Modules** : `core` (piste, autorisations, passages, incidents, classement), `checkpoints`,
  `manual-stations`, `live-show`, `live-display`, `live-reliability`, `radio`, `radio-floor`,
  `radio-group`, `radio-signaling`, `radio-quality`, `turn-credentials`, `auth`, `audit-log`,
  `phase2*` (registres, portail public, rapports), `phase3*` (observations, corrections, lots hors
  ligne signés), `registrations`, `workflows`, `dashboard`, `readiness`, `timing-diagnostics`.
- **Pages** : `/` (application 18 modules), `/pc-course.html` (4 écrans), `/benevole.html`,
  `/station.html`, `/radio.html`, `/live.html`, `/revue-hors-ligne.html`.
  `public/stations.html` existe mais n'est pas servie (page morte, héritage V22).
- **Tests** : 45 fichiers, 263 tests (`npm test`) ; 16 étapes navigateur (`npm run test:e2e`).
- **Secrets et configuration** (variables d'environnement, jamais dans le dépôt) : `NSR_USERS_FILE`
  (active le mode sécurisé), `NSR_DATA_FILE`, `NSR_AUDIT_FILE`, `NSR_TURN_URL`, `NSR_TURN_SECRET`,
  `NSR_DEPART_HMAC_KEY`, `NSR_ARRIVEE_HMAC_KEY`, `NSR_ENABLE_PUBLIC_INTAKE`, `NSR_RADIO_LOCAL_TEST`,
  `DEMO_TOKEN`, `PORT`. Aucun secret trouvé dans les sources. Le jeton de démonstration par défaut
  (`demo-local`) est public par nature.

### Deux modes

- **Démonstration** (par défaut) : pas de comptes ; le rôle est choisi par un en-tête. Radio, stations,
  checkpoints et console PC sont **désactivés**. Ne jamais exposer sur un réseau.
- **Sécurisé** (`NSR_USERS_FILE`) : comptes `scrypt`, sessions de 8 h en mémoire, blocage après 5 échecs.

## 3. Chronométrage — trois stations humaines

**Fait et vérifié (tests unitaires, intégration HTTP, navigateur)**
- Un seul appui par poste. L'appui DÉPART déclenche le départ réel **à travers tous les contrôles
  existants** (autorisation unique, piste ouverte et déclarée libre, checkpoints verts, postes couverts,
  aucun incident majeur) ; s'il en manque un, rien n'est enregistré.
- Départ refusé si l'un des trois postes n'a pas d'horloge valide (échec fermé).
- Synchronisation continue : rafale de 5 mesures toutes les 15 s, meilleure latence retenue ; décalage,
  incertitude (demi-latence + dérive estimée) et dérive calculés côté serveur, par appareil.
  Référence de temps signée par le serveur. Horloge monotone côté navigateur.
- États : FIABLE (≤ 45 s, ≤ ±75 ms), DÉGRADÉE, NON FIABLE (> 120 s ou > ±150 ms).
- Intermédiaire : seulement pour la caisse en piste, postérieur au départ, une fois.
- Arrivée avec horloge non fiable : le passage est clos (la caisse est arrivée) mais **aucun temps
  n'est produit** ; le classement officiel est bloqué jusqu'à correction motivée de la direction.
- Idempotence : un appui renvoyé après coupure réseau ne crée pas de second horodatage.
- Temps repris par le classement et l'écran spectateurs ; toujours provisoires, jamais certifiés.

**Partiel**
- L'incertitude publiée est celle de l'horloge. Le **temps de réaction humain** (0,1 à 0,3 s par appui)
  n'est ni mesuré ni compensé : la précision réelle est de l'ordre de quelques dixièmes de seconde.
- Un départ déclenché depuis le PC COURSE (secours) est daté à l'horloge du serveur, latence non compensée.
- Le classement regroupe par numéro et nom ; les catégories viennent de la fiche LIVE de l'équipe,
  pas des inscriptions. Aucune règle de règlement (manches, pénalités, ex æquo) n'est codée.
- Deux circuits de correction coexistent (`ranking/correct` et `phase3/correction`) sans lien entre eux.

**Non fait**
- Essai avec trois téléphones réels sur le réseau du site ; mesure de la dérive sur une journée.
- Saisie hors ligne à la station (aujourd'hui : sans réseau, pas de temps).
- Chronométrage de secours intégré (le contrôle « secours vérifié » est une déclaration humaine).

## 4. Radio course WebRTC

**Fait et vérifié en navigateur, sur une seule machine, sans relais**
- Canal général : un seul émetteur (arbitrage serveur), bail renouvelé pendant l'appui, 60 s au plus,
  expiration automatique si le poste disparaît.
- Liaisons établies à l'entrée dans le canal ; parler branche le micro sans renégociation
  (30 ms entre l'appui et l'ouverture de l'écoute en boucle locale — ce chiffre ne dit rien d'un réseau mobile).
- Chaque poste n'écoute que le flux désigné par le serveur.
- Le PC COURSE voit le nom et le secteur du locuteur sur la carte ; un autre bénévole voit « Autre poste ».
- Un bénévole ne peut pas initier d'appel privé (refus serveur).
- Reconstruction automatique d'une liaison rompue (3 tentatives), tolérance de 5 s aux micro-coupures,
  déconnexion franche et reconnexion explicite après perte du serveur.
- Mesures de qualité (latence, pertes, échecs ICE) visibles du PC COURSE seulement.
- Identifiants TURN éphémères (coturn, secret partagé) ; `NSR_RADIO_LOCAL_TEST=1` autorise un essai sans relais.

**Partiel**
- Signalisation par interrogation HTTP (0,7 s) : l'entrée dans le canal prend quelques secondes.
- La limitation « un seul émetteur » est appliquée à l'écoute ; un navigateur modifié pourrait émettre
  sans être entendu par les postes honnêtes, mais consommerait de la bande passante.
- Le son peut exiger un geste (« Activer le son ») sur iOS ; non vérifié.
- Les cartes utilisent les coordonnées fixes des postes (pas de GPS, conformément à la demande).

**Non fait**
- **Aucun essai sur iPhone ou Android réels, ni sur réseau mobile, ni à travers un relais TURN.**
- Pas de SFU : 9 postes au plus. Au-delà, mediasoup ou LiveKit est nécessaire ; TURN seul ne diffuse pas à un groupe.
- Audio en arrière-plan ou écran verrouillé (limite des navigateurs mobiles) : le micro est coupé volontairement.
- Aucun serveur TURN installé ; HTTPS absent (le serveur n'écoute qu'en local).
- Le STOP COURSE passe par l'état des checkpoints (HTTP), indépendant de l'audio — mais il dépend du même
  réseau et du même serveur. **Les radios physiques restent le seul moyen de sécurité.**

## 5. Sécurité

**Vérifié par tests** : départ bloqué par défaut ; autorisation unique et consommée ; une seule caisse en
piste ; un rouge ferme la piste et annule l'autorisation en attente ; un vert, une résolution d'incident
ou un retour réseau ne rouvrent jamais la piste ; réouverture réservée à direction/sécurité avec motif ;
un bénévole ne voit et ne modifie que son secteur et ne peut pas lever un rouge ; journal d'audit dont
toute altération est détectée.

**Risques restants avant toute exposition réseau**
1. Pas de HTTPS ni de proxy : le serveur n'écoute que `127.0.0.1`. Un déploiement multi-appareils exige
   TLS, en-têtes de sécurité (CSP : plusieurs pages ont encore du script en ligne), limitation de débit.
2. Sessions et état radio en mémoire : perdus au redémarrage. Processus unique, pas de haute disponibilité.
3. Données dans un fichier JSON réécrit en entier à chaque action ; pas de sauvegarde, pas de chiffrement au repos.
4. Le journal chaîné détecte une altération mais ne l'empêche pas : il faut une copie externe.
5. L'association secteur ↔ bénévole exige que le poste radio porte l'identifiant du checkpoint (à simplifier).
6. Les actions de course consignent le **rôle**, pas l'identité de la personne (sauf stations et radio).
7. Pas de procédure de perte de poste automatique : si la tablette d'un bénévole s'éteint, son secteur
   reste dans son dernier état. Un contrôle de présence (battement) reste à ajouter.
8. Aucun test de charge, de concurrence multi-processus, d'accessibilité ou de pénétration.

## 6. Les 18 modules

Seuls sont réellement spécialisés : PC COURSE/sécurité (M15), chronométrage (M04), une partie des
inscriptions et documents (M02), les registres véhicules, bénévoles, sponsors, finances, logistique,
autorisations et communications (suivi par fiches, e-mails jamais envoyés automatiquement).
Les autres modules sont des **fiches génériques** (titre, quatre champs, statut) : ce ne sont pas des
workflows complets. Non faits : contrôle technique détaillé, passeport équipe et QR, autorisations
parentales de bout en bout, consentements image liés aux inscriptions, RGPD (export, effacement, durées),
assistant IA, rapports, paiement, sponsors au-delà du suivi.

## 7. Suite proposée

1. Essai terrain radio et stations avec les vrais téléphones, sur un réseau local avec TLS et coturn
   (sans AWS) ; relever latence, pertes, comportement iOS.
2. Contrôle de présence des postes (battement) avec fermeture de piste à la perte d'un poste critique.
3. Identité nominative dans tout le journal ; fusion des deux circuits de correction.
4. PC COURSE : commandes complètes sur les quatre écrans (aujourd'hui surtout de la lecture).
5. Catégories et règlement reliés aux inscriptions ; consentements des mineurs reliés au LIVE.
6. SFU si plus de 9 postes ; base de données et sauvegardes ; puis seulement l'infrastructure (eu-west-3), sur ordre.

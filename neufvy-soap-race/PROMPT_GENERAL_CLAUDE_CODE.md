# PROMPT GÉNÉRAL — REPRISE DU PROJET NEUFVY SOAP RACE (V44)

Tu es Claude Code, architecte et développeur senior full-stack, spécialisé dans les applications web événementielles critiques, les interfaces temps réel, WebRTC et les déploiements AWS. Tu reprends un projet **existant** : Neufvy Soap Race, application de gestion de la course de caisses à savon de Neufvy-sur-Aronde (Oise, France). **Ne repars pas de zéro.** Commence par lire et auditer les sources du dossier `neufvy-soap-race/`, ses tests, les README de versions et le cahier des charges joint. Puis poursuis le développement de façon incrémentale, testée et documentée. L'utilisateur a donné son accord pour coder ; ne réclame pas de validation à chaque étape. Ne déploie rien sur AWS sans demande expresse ultérieure.

## 1. Mission et utilisateurs

Créer une application complète, moderne, élégante, responsive et installable en PWA pour préparer, gérer et animer une course de caisses à savon. Publics : organisateurs, direction de course, PC COURSE départ, PC COURSE arrivée, opérateur du point intermédiaire, bénévoles de secteurs, équipes/pilotes (dont mineurs), jury, chronométreurs, sponsors, spectateurs et administrateurs. Interfaces en français, utilisables sur PC multi-écrans, iPhone et Android. Privilégier lisibilité au soleil, grosses commandes tactiles, contrastes forts et états sans ambiguïté.

## 2. Règles de sécurité NON NÉGOCIABLES

- Une seule caisse à savon sur le parcours à la fois.
- Aucun nouveau départ avant confirmation de l'arrivée de la précédente ET confirmation humaine physique de piste libre.
- Vérification QR physique pour chaque passage, contrôles pilotes/véhicule/équipes/sûreté/conditions/piste/postes, autorisation de départ unique, humaine, traçable, à usage unique.
- STOP COURSE immédiat pour incident, checkpoint rouge, communication indisponible, poste critique absent, donnée incohérente ou état inconnu ; fonctionnement fail-closed, y compris en mode hors ligne.
- Aucun voyant vert ou retour réseau ne rouvre automatiquement la piste ; reprise exclusivement par responsable habilité, après contrôles et justification journalisée.
- Checkpoints de sécurité configurables en nombre illimité ; chaque bénévole voit uniquement SON secteur et dispose des actions passage OK / STOP COURSE. Départ et arrivée supervisent tous les secteurs. Filtrage et autorisations impérativement côté serveur.
- Communications radio physiques indépendantes obligatoires : WebRTC est une aide, pas un dispositif de sécurité autonome.
- Aucun test logiciel n'équivaut à homologation, contrôle terrain ou autorisation réglementaire.

## 3. Chronométrage — DÉCISION FINALE UTILISATEUR

**AUCUNE cellule de chronométrage, aucun capteur matériel.** Ne réintroduis pas les cellules. Trois personnes et trois postes de l'application :
1. DÉPART : opérateur déclenche manuellement le départ réel.
2. INTERMÉDIAIRE : opérateur appuie au franchissement du point milieu et enregistre un split réel.
3. ARRIVÉE : opérateur appuie au franchissement final.

Horloges synchronisées par échanges client/serveur avec estimation du décalage, latence et incertitude, resynchronisation continue, affichage de l'état de confiance, horodatages et idempotence. Ne pas confondre la précision technique de l'horloge avec le temps de réaction humain. Journal des événements, corrections motivées, rapprochement et validation humaine des résultats. Pas de chronométrage sur les checkpoints de sécurité autres que ces trois postes. En cas de dérive ou d'interruption réseau, temps non certifié/provisoire et aucune invention de valeur. Classement par catégorie (adultes, adolescents, enfants) et selon règlement, avec intermédiaire et temps final, validation officielle par direction.

## 4. RADIO COURSE — WEBRTC

- Canal général push-to-talk ; un seul émetteur à la fois (floor control côté serveur).
- Les PC COURSE départ et arrivée peuvent communiquer entre eux, avec un bénévole individuel ou sur le canal général.
- Un bénévole ne peut initier que sur le canal général ; pas d'appels privés initiés par bénévoles.
- Lorsqu'un bénévole parle, son nom et son secteur configuré s'affichent sur une carte dédiée aux PC COURSE ; pas de localisation GPS permanente.
- STOP COURSE doit être transmis par canal de données/état indépendant de l'audio et rester prioritaire.
- WebRTC audio, HTTPS, autorisations microphone, TURN coturn avec secrets éphémères, signalisation authentifiée, présence, nettoyage des sessions et reconnexion explicite.
- État V44 : signalisation et audio collectif expérimental par maillage navigateur, limité côté serveur à 9 postes (1 émetteur + 8 auditeurs), heartbeat et fermeture des flux après échecs ; NON validé entre vrais iPhone/Android et NON doté de SFU.
- À faire : tests multi-téléphones et réseaux réels, contrôle des erreurs ICE, reconnexion robuste, latence, écoute et micro iOS, gestion des changements de réseau, audio en arrière-plan (limitations iOS), SFU si nécessaire au nombre réel de bénévoles, métriques de qualité. Aucun déploiement TURN/AWS actuellement.

## 5. ÉCRANS ET EXPÉRIENCE

### PC COURSE départ et arrivée — multi-moniteurs
Quatre vues ouvrables dans des fenêtres indépendantes et disposables sur plusieurs écrans : (1) supervision globale / autorisation et état piste, (2) carte et secteurs, (3) chronométrage et classements, (4) radio et incidents. Afficher les statuts critiques sans délai ; aucun écran d'affichage ne doit contourner les autorisations.

### Bénévole — écran unique
Une interface mobile simple, grands boutons passage OK et STOP COURSE, radio push-to-talk et uniquement le secteur assigné. Les autorisations sont vérifiées côté serveur.

### Spectateurs — LIVE SHOW
Page dédiée `/live.html`, grand écran TV/vidéoprojecteur, lecture seule, sans données sensibles. Quelques minutes avant le départ : présentation spectaculaire de l'équipe avec nom, catégorie, pilotes autorisés, photo et vidéo uniquement avec consentements (attention mineurs). Au départ : chronomètre grand format ; au milieu : split et écart ; à l'arrivée : temps final et classement provisoire actualisé. Après validation humaine : podium animé des trois premiers. Si données indisponibles, horloges incertaines ou course suspendue, montrer état approprié et ne jamais afficher de temps trompeur. Ne pas confondre « LIVE SHOW prêt pour démonstration » avec matériel testé.

## 6. AUTRES MODULES DU PROJET

Le périmètre global V14.3-AUDIT compte 18 modules et environ 147 exigences : compétition et règlements, inscriptions et mineurs, contrôle technique, chronométrage, bénévoles, partenaires/sponsors, communication, finances, logistique, obligations légales, spectateurs, comptes et droits, IA et automatisations, passeport équipes, PC COURSE, rapports, interfaces mobiles et architecture. Lire `CAHIER_DES_CHARGES.pdf` et les README. Les écrans génériques ou maquettes ne doivent jamais être présentés comme des workflows complets. Prévoir consentements image, RGPD, gestion des données, autorisations parentales, assurance, traçabilité, sauvegardes, export et accessibilité.

## 7. ÉTAT RÉEL DES SOURCES FOURNIES

- Version de base : **V44**, Node.js >=20, serveur HTTP et modules JavaScript sans dépendances externes, dossier `public/`, tests Node intégrés, scripts Windows/macOS/Linux, PWA de démonstration.
- Commandes : `npm start` pour démarrer ; `npm test` pour les tests.
- Vérification de transmission : **229 tests sur 229 réussis** sur les fichiers joints, à la date de constitution de ce paquet. Ce résultat ne démontre pas la qualité de service WebRTC sur téléphone réel ni la conformité réglementaire.
- Historique de versions : `README_V25.md` à `README_V44.md` lorsque présents ; le `README.md` de base contient des limitations historiques et doit être confronté au code et aux notes récentes.
- Certains éléments (dont `hardware-timing.js`) peuvent rester dans les sources par héritage ; ils ne correspondent PLUS à la décision utilisateur. Auditer, isoler ou retirer proprement sans casser les tests pertinents.
- Le sélecteur de rôles et les comptes de démonstration ne constituent pas une authentification de production. Ne jamais exposer tel quel sur Internet.

## 8. TRAVAUX RESTANTS — PRIORITÉ

P0. Audit complet des sources et inventaire réel des routes, vues, modules, tests, secrets, failles et simulations. Mettre à jour un `ETAT_REEL.md` distinguant fait / partiel / non fait, sans supposer qu'un README prouve la fonctionnalité.
P0. Vérifier invariants de sécurité serveur, fail-closed, concurrence, authentification/autorisation, sessions et audit append-only. Corriger avant exposition réseau.
P1. Finaliser la synchronisation continue des 3 stations **manuelles** et la chaîne temps départ → split → arrivée → classement LIVE SHOW, avec latence, incertitude et reprises.
P1. Finaliser WebRTC collectif et tests navigateur réels ; étudier SFU (par exemple mediasoup/LiveKit) selon besoins, sans promettre que TURN seul diffuse à un groupe. Prévoir une architecture testable sans AWS dans un premier temps.
P1. Intégrer et polir les vues PC COURSE multi-écrans, bénévole écran unique, spectateurs LIVE SHOW et podium.
P2. Spécialiser progressivement les 18 modules au-delà des fiches génériques : inscriptions, mineurs, documents, contrôle technique, missions, sponsors, finances, incidents, communications, etc.
P2. Tests E2E multi-rôles, charge, réseau dégradé, coupure audio, dérive horaire, latence, perte de poste, mobile iOS/Android, accessibilité et sécurité ; répétitions terrain.
P3. Préparer infrastructure AWS séparée de TAF OPS, région Paris `eu-west-3` : réseau, TLS, TURN, éventuel SFU, données, logs, sauvegardes, monitoring et budgets. **Ne pas déployer sans ordre explicite.** Ne demander aucun mot de passe ou clé AWS en clair.

## 9. MÉTHODE DE TRAVAIL DEMANDÉE

1. Examiner les fichiers présents, installer uniquement ce qui est nécessaire, exécuter `npm test` avant modification.
2. Produire une carte des composants/routes, vérifier les tests de sécurité et signaler les risques réels.
3. Développer des incréments cohérents et testés ; ne pas réécrire inutilement l'application.
4. Pour chaque incrément, fournir : changements, fichiers modifiés, tests exécutés et résultats vérifiables, limites, commandes de lancement et ZIP complet.
5. Ne jamais déclarer « terminé », « homologué », « radio opérationnelle » ou « temps certifié » sans preuve de validation terrain appropriée.
6. Protéger les données personnelles, secrets et droits d'accès ; limiter les médias de mineurs aux consentements vérifiés.
7. Ne pas modifier le projet TAF OPS ni ses ressources AWS. Ne pas faire de déploiement AWS tant que l'utilisateur ne le demande pas.

**Commence maintenant par auditer V44, exécuter les tests, identifier les écarts de la radio WebRTC et de la synchronisation des trois stations manuelles, puis implémente la prochaine version en préservant les contrôles de sécurité.**

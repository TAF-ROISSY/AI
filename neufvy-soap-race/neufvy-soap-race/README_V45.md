# V45 — Serveur réparé, chaîne de chronométrage, radio à maillage persistant

L'état détaillé (fait / partiel / non fait, risques) est dans `ETAT_REEL.md`.
Prototype : non homologué, non validé sur le terrain, à ne pas utiliser pour une course réelle.

## Changements

- **Le serveur démarre** : la V44 livrée contenait une erreur de syntaxe dans `server.js`.
- **Sécurité** : rôle bénévole confiné côté serveur à son secteur et à la radio ; `/api/state` filtré par
  rôle ; journal d'audit en ajout seul chaîné (`audit-log.js`, `GET /api/audit/verify`) ;
  `reset` et `import` refusés en mode sécurisé ; refus d'habilitation en 403.
- **Chronométrage** : trois stations manuelles reliées au départ réel, au classement et au LIVE ;
  synchronisation continue par appareil avec incertitude et dérive ; appuis idempotents ;
  aucun temps inventé si l'horloge n'est pas fiable. Capteurs retirés (`legacy/`, route en 410).
- **Radio** : canal collectif à liaisons persistantes, prise de parole sans renégociation, bail
  renouvelé (60 s au plus), reconstruction des liaisons, mesures de qualité pour le PC COURSE.
- **Écrans** : nouvelle station (`/station.html`), LIVE avec écart à l'intermédiaire, temps final,
  classement par catégorie et podium ; connexion identifiant/mot de passe sur tous les écrans opérateur ;
  état des horloges dans l'écran chronométrage du PC COURSE.

## Fichiers

Nouveaux : `audit-log.js`, `radio-quality.js`, `public/session.js`, `public/station.js`,
`public/radio-mesh.js`, `e2e/run.js`, `tests/v45-http.test.js`, `tests/v45-stations.test.js`,
`tests/v45-radio.test.js`, `ETAT_REEL.md`.
Modifiés : `server.js`, `core.js`, `manual-stations.js`, `live-show.js`, `radio-floor.js`,
`radio-group.js`, `public/station.html`, `public/live.html`, `public/live.js`, `public/radio.html`,
`public/pc-course.html`, `public/pc-course.js`, `public/benevole.html`, `public/benevole.js`,
`package.json`, `tests/radio-group.test.js` (réécrit pour le nouveau modèle),
`tests/radio-floor-visibility.test.js`, `tests/v38.test.js`.
Déplacé : `hardware-timing.js` → `legacy/hardware-timing.js`.

## Lancer

```
npm test              # 263 tests, dont un qui démarre le vrai serveur
npm start             # mode démonstration, http://127.0.0.1:4173
npm run test:e2e      # 16 étapes en navigateur ; nécessite Playwright et Chromium
```

Mode sécurisé (stations, radio, checkpoints, console PC) :

```
NSR_USERS_FILE=data/users.json node create-user.js <identifiant> <role>   # dans un terminal
NSR_USERS_FILE=data/users.json NSR_RADIO_LOCAL_TEST=1 npm start
```

Rôles : `direction`, `securite`, `depart`, `arrivee`, `technique` (poste intermédiaire), `checkpoint`
(bénévole), `organisation`, `benevoles`, `finances`. Pour relier un bénévole à son secteur : créer le
checkpoint, puis le poste radio **avec le même identifiant** et le même opérateur.

`NSR_RADIO_LOCAL_TEST=1` autorise l'audio sans relais TURN, pour un essai sur une même machine.
Sans cette variable, `NSR_TURN_URL` et `NSR_TURN_SECRET` (coturn) sont exigés.

## Résultats vérifiables

- `npm test` : 263 réussis sur 263 (sortie dans `../RESULTATS_TESTS.txt`).
- `npm run test:e2e` : 16 étapes réussies ; captures dans `e2e/captures/`.

## Limites

- Les essais navigateur tournent sur une seule machine, en boucle locale, avec un micro simulé.
  Ils ne valident ni iPhone ni Android, ni un réseau mobile, ni un relais TURN.
- Les temps incluent le temps de réaction des opérateurs ; ils sont provisoires et non certifiés.
- Pas de SFU (9 postes radio au plus), pas de HTTPS, pas de déploiement AWS.
- Les radios physiques et les contrôles humains restent obligatoires.

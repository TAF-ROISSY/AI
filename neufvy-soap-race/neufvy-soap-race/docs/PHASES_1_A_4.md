# Feuille de route et critères de réception — Neufvy Soap Race

**Statut : en développement.** Aucune homologation de sécurité ni déploiement AWS réalisé.

## Phase 1 — Accès iPhone, Android, Mac et Windows
- [x] Prototype PWA avec manifest et service worker.
- [x] Infrastructure de déploiement S3 privé + CloudFront OAC préparée dans le dépôt GitHub, dossier `deploy/`.
- [ ] Déployer réellement sur le compte AWS (accès AWS requis).
- [ ] Tester installation iOS Safari, Android Chrome et macOS/Windows.
- [ ] Authentification de production Cognito, MFA, rôles, journalisation, sauvegardes.
- [ ] Backend et API AWS partagés (la démo statique ne synchronise pas les appareils).

## Phase 2 — Organisation
- [x] Prototype local inscriptions, fiches, workflow et bénévoles.
- [ ] Compléter les 18 modules avec les 147 exigences maîtresses V14.3-AUDIT.
- [ ] Documents, paiement, équipes, véhicules, mineurs et RGPD.
- [ ] E-mails externes exclusivement ; aucune notification SMS/push.
- [ ] Tests de parcours utilisateur complets et de permissions.

## Phase 3 — Course
- [x] Simulation locale de la logique fail-closed et tests unitaires.
- [ ] Deux stations de chronométrage réellement indépendantes, synchronisées et testées avec matériel.
- [ ] Contrôle QR physique obligatoire avant chaque départ, preuve auditable.
- [ ] Un seul véhicule en piste ; piste libre constatée physiquement ; autorisation humaine à usage unique.
- [ ] Neutralisation automatique et manuelle, radio indépendante, procédure de secours, exercice terrain.
- [ ] Aucun réarmement automatique, aucune exploitation réelle sans validation humaine.

## Phase 4 — Validation
- [ ] Tests sécurité, tests d'intrusion, charge, restauration, offline fail-closed, RGPD.
- [ ] Répétition générale et vérification terrain par les responsables habilités.
- [ ] Vérification conformité administrative, assurance, secours et autorisations.
- [ ] Procès-verbal de recette signé et décision explicite de mise en service.

## Restrictions impératives
Le prototype est une démonstration. Ne jamais interpréter le passage de tests automatisés comme une autorisation de départ réel. Ne pas mettre le serveur local `server.js` en accès Internet : son mode démonstration et son stockage fichier ne sont pas une architecture de production.

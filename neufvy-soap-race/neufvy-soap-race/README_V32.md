# V32 — Confidentialité des secteurs et contrôle radio

- L’API `GET /api/checkpoints` ne livre désormais au bénévole authentifié **que son checkpoint** et l’information globale minimale `trackBlocked`. Elle refuse le mode démo et les affectations incohérentes entre secteur radio et sécurité.
- Les postes PC départ, arrivée et supervision conservent la vue générale.
- Le verrou de parole radio interdit à un opérateur ayant le même nom mais un rôle ou secteur différent de reprendre le canal.
- Ces contrôles sont **côté serveur**, pas seulement des filtres d’interface.
- Les essais de navigateur, de sécurité terrain et d’audio collectif restent à réaliser. La radio physique indépendante demeure obligatoire.

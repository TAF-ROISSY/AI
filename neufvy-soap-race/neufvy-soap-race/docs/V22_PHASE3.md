# V22 — Vérification d'intégrité des lots hors ligne

Module `phase3-batch.js` : création d'un manifeste SHA-256 déterministe pour un lot de 1 à 100 brouillons ; contrôle du nombre et de l'empreinte avant examen humain.

Route `POST /api/phase3/offline/preflight` (direction/sécurité) : `{ "entries": [...], "manifest": { "schema":"NSR-OFFLINE-V1", "count":1, "sha256":"..." } }`.

Ce contrôle détecte des altérations accidentelles **mais ne prouve ni l'identité de l'auteur, ni l'exactitude de l'horloge, ni la provenance du fichier**. Un attaquant peut recalculer l'empreinte. Aucun brouillon n'est automatiquement importé ou transformé en chronométrage officiel. La sécurité des départs reste indépendante.

À faire : signature cryptographique liée à l'appareil et gestion des clés, stockage chiffré, test matériel de deux horloges indépendantes, revue sécurité et déploiement authentifié.

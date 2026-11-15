# V29 — Audio WebRTC expérimental

La page `/radio.html` dispose désormais d’un appel audio individuel initié par le PC COURSE vers un poste connecté. Le destinataire répond automatiquement à l’offre dans sa page ouverte, après autorisation du microphone. Le navigateur peut demander une interaction utilisateur pour la lecture.

**Limitations importantes** : aucun audio de groupe, aucune diffusion à tous, aucune carte géographique réelle, pas de STUN/TURN configuré (connexions principalement sur un même réseau), aucune garantie sur iPhone verrouillé, aucun appel d’urgence fiable. Ne pas utiliser pour la sécurité de la course. HTTPS requis hors localhost. Le serveur doit être en mode authentifié.

Les commandes de sécurité et les radios physiques restent indépendantes.

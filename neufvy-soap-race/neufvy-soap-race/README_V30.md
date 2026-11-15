# V30 — Radio Course : correction de la signalisation et carte schématique

- Corrige un défaut V29 : un bénévole peut maintenant répondre à un appel autorisé du PC COURSE et envoyer ses candidats ICE, sans pouvoir initier un appel privé.
- Une négociation WebRTC est associée à une paire de postes; les tiers ne peuvent pas injecter de signaux. Un poste déjà engagé refuse un deuxième appel.
- Le raccrochage supprime cette autorisation temporaire.
- Carte schématique SVG des postes visibles, uniquement si leurs coordonnées sont configurées. Les événements START/SOS sont mis en évidence; il ne s'agit **pas** d'une géolocalisation en direct.
- Le mode audio reste expérimental : pas de canal collectif audio, pas de relais TURN, pas de test matériel ni d'assurance de fonctionnement iPhone verrouillé.
- Ne remplace jamais les radios physiques de sécurité ni les boutons STOP COURSE.

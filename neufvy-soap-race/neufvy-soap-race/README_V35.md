# V35 — Radio collective : signalisation de groupe

Ajout de `/api/radio/group/join`, `/api/radio/group/participants` et `/api/radio/group/signal` (mode authentifié uniquement). Les offres de connexion WebRTC ne peuvent être initiées que par le titulaire du canal PTT; les réponses doivent cibler ce titulaire. Le serveur n’achemine aucun flux audio.

**Limites :** pas encore de diffusion audio collective opérationnelle dans le navigateur, pas de serveur SFU, TURN non déployé, pas de tests iPhone réels. Les identifiants des clients de groupe ne doivent pas être considérés comme secrets; la sécurité repose sur les sessions serveur. Un contrôle de sécurité terrain indépendant reste obligatoire.

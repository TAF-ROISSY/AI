# V40 — Robustesse écran spectateurs

- Chronomètre public indicatif masqué en cas de données invalides, de suspension ou de perte de données > 6 s.
- Évite qu'une réponse réseau ancienne écrase un état plus récent.
- Évite de recharger les vidéos/photos à chaque rafraîchissement.
- Filtre les URL média vers HTTPS (ou HTTP sur même origine, uniquement en environnement local).
- 7 nouveaux tests unitaires de règles d'affichage (214 au total).

## Non terminé pour exploitation réelle

Tests navigateur et multi-écrans sur appareils réels, essais de capteurs et synchronisation des horloges, radio collective réelle, homologation opérationnelle, AWS. La sécurité de piste reste indépendante de l'écran public.

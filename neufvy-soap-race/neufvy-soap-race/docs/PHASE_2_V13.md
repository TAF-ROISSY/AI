# Phase 2 — V13, état vérifié

## Implémenté et testé localement
- Sept registres administratifs, validations et historique : véhicules, bénévoles, sponsors, finances, logistique, autorisations, communications.
- Interfaces administratives existantes des registres et exports CSV.
- Portail d'inscription : API d'entrée publique (catégories ENFANT/ADO/ADULTE, quotas, consentement à la notice RGPD, représentant légal), revue humaine des dossiers mineurs.
- File d'e-mails en brouillon, validation par direction, **aucun envoi automatique**.
- Six tests nouveaux, 58 tests au total.

## Activation limitée au développement
- `NSR_ENABLE_PUBLIC_INTAKE=1` autorise la route publique de dépôt des dossiers **uniquement** si la direction a ouvert les inscriptions via l'API sécurisée. Ne pas activer en production.
- GET `/api/public/registration-config`, POST `/api/public/register`.
- GET `/api/phase2/public`, POST `/api/phase2/public/config`, `/api/phase2/public/review`, `/api/phase2/email/draft`, `/api/phase2/email/approve`.

## Blocages à lever avant de déclarer la phase 2 terminée
- Portail public ergonomique et accessible, anti-abus, quotas atomiques en base partagée, politique de conservation/suppression RGPD, vérification d'identité/âge.
- Stockage chiffré des documents, contrôle antivirus, accès par rôle, justificatifs d'autorisation parentale.
- Authentification cloud, base de données AWS, journaux, sauvegardes, tests iPhone/Android.
- Intégration d'un fournisseur d'e-mail transactionnel avec gestion des consentements, erreurs et traçabilité.
- Paiements uniquement si décidés, via prestataire agréé (aucune collecte de carte bancaire dans l'app).
- Recette complète des 18 modules et validation humaine des processus.

Ce logiciel est une **démonstration**, pas une application homologuée pour une course réelle.

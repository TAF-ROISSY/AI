# Phase 2 — état V11

Les 7 registres métiers ont des écrans de création, consultation et mise à jour de statut dans l'interface locale : véhicules, bénévoles administratifs, sponsors, finances, logistique, autorisations et communications e-mail. Les inscriptions et les postes critiques possèdent des écrans séparés. Les contrôles d'accès côté API, validations des champs, historiques et tests existent.

**Limites importantes :** application de démonstration locale sans hébergement ni synchronisation cloud ; références documentaires uniquement, sans upload binaire ni signature électronique ; aucun paiement intégré ; aucune émission d'e-mail réelle ; aucune inscription publique sans authentification ; pas de gestion RGPD complète ; aucune vérification terrain/homologation. Les statuts d'autorisation et d'assurance sont déclaratifs et ne prouvent pas leur validité. Ne pas saisir de données personnelles réelles de mineurs dans le mode démonstration.

La phase 2 **n'est pas intégralement terminée pour la production**. À réaliser : portail public et consentements, pièces jointes sécurisées et rétention, justificatifs, paiement éventuel via prestataire, modèles et envoi e-mail avec consentement, règles de quotas/catégories, notifications internes, exports et impression, tests E2E, intégration AWS et contrôle RGPD.

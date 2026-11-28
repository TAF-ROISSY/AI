# Spécifications et critères de recette

Le tableau des quinze modules dans [README.md](README.md) décrit le périmètre fonctionnel et la recette restante. Le français est la langue d'interface actuelle. La recette cible également des échanges en anglais.

Pour l'import de connaissances, soumettre ce prompt séparément à ChatGPT, Claude et Gemini. Examiner le résultat avant import et retirer les données confidentielles qui ne doivent pas quitter leur environnement.

> Exporte uniquement les faits me concernant auxquels tu as réellement accès. Produit un tableau JSON d'objets avec `universe` (personal ou work), `text`, `source` et `observed_at`. Pour toute date inconnue, utilise null. Sépare les préférences, décisions et procédures. Conserve les désaccords avec leurs sources. Omet les mots de passe, jetons et données d'autres personnes. N'infère pas de faits manquants.

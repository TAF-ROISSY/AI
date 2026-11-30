# Rapport de tests

Commande exécutée : `sh jarvis/tests/check.sh`. Résultat : six tests JavaScript et vingt-huit tests Python réussis, plus contrôles de syntaxe JavaScript.

- JavaScript : cache, interruption vocale et contrôle de la saisie en conduite, avec doubles de navigateur.
- SQLite réel : plafonds, concurrence, déduplication persistante, dépassement constaté et mémoire séparée par univers.
- Routage : adaptateurs simulés et registre SQLite réel. Basculement, filtrage et réservation après résultat incertain.

- Opérations locales : système et dossiers configurés sur Mac, refus et journalisation, droits par opération et échec du journal avant exécution.
- Maintenance et alertes : décision à partir de mesures fournies, horaires de Paris et politiques de priorité.

Les essais sur appareils, API externes, comptes professionnels et préproduction sont encore à réaliser. Aucun appel IA payant effectué.

Le test HTTP a servi le client sur la boucle locale, vérifié le contrôle d’accès, enregistré une note et relu la note après redémarrage sur la même base. Il a aussi vérifié que le code serveur ne figure pas parmi les ressources servies. Le navigateur et AWS restent à tester.

Six tests TAF OPS sur réponses simulées couvrent identité, droits, routes, filtres, décimales, refus amont et redirections. Aucun appel vers TAF OPS réel.

Rappels : planification, échéance, priorité, concurrence, annulation et accusé de lecture sur SQLite, avec vérification HTTP après redémarrage. Import mémoire : rejet atomique d'un lot invalide, provenance, déduplication et séparation des univers.

Bilan du 29 novembre 2026 : 34 tests réussis en local. Les nouveaux tests couvrent les états du réacteur, le manifeste, les réglages de voix, les contrats IA simulés, l’export de notes, les rappels périodiques, l’extension TAF sur double, le briefing, l’agent local, les chemins autorisés et la lecture du budget. Le scénario HTTP couvre aussi les alertes et le registre de connecteurs. Aucun fournisseur ou service réel n’a été appelé.

Deuxième passage du 29 novembre 2026 : 47 tests locaux réussis, dont les parcours HTTP du dialogue et du budget simulés, et les composants d’approbation, d’identité, de sauvegarde et de connecteurs. Aucune dépense IA ni opération de production.

Troisième passage : 58 tests locaux réussis (9 JavaScript et 49 Python). La recette HTTP couvre notamment les corrections de notes depuis le dialogue et le refus d'une adresse d'hôte extérieure. Les appels TAF OPS, Microsoft et IA restent simulés.

Recettes locales supplémentaires : 62 tests réussis (10 JavaScript et 52 Python). Le parcours HTTP vérifie la comparaison de fournisseurs simulés et la validation unique d’un rappel. Le test MCP démarre un vrai processus local et vérifie ses réponses JSON-RPC. Les essais d’iCloud et des embeddings utilisent des doubles.

Lot fil d’alertes et retour arrière : 64 tests locaux réussis. Exercice indépendant avec l’archive réelle de `7806cd8`, vérification de la note sauvegardée et 62 tests réussis dans la copie restaurée. Aucun service AWS ni fournisseur réel appelé.

Recette de diagnostic : 66 tests locaux réussis. Un processus agent transmet le diagnostic par HTTP local, le propriétaire peut le consulter et un nouvel envoi du même appareil est refusé après arrêt. Aucun appareil distant ni service AWS utilisé.

Notifications navigateur et réglages : 69 tests automatisés réussis. Essai supplémentaire dans un vrai processus Chrome avec un profil temporaire, un serveur de recette local et des tailles de fenêtre portrait/paysage simulées. Vérifications : fil d'alertes, notification urgente silencieuse sans texte du rappel, et accusé de lecture. Android, iOS, Web Push en arrière-plan et périphériques audio réels restent hors de cet essai.

Interruption et transports : 77 tests exécutés avec les dépendances Web Push facultatives, tous réussis. Le test de microphone est simulé. Le test Web Push génère, intercepte et déchiffre localement un vrai message sans contacter de service externe. Chrome a de nouveau réussi la recette du fil, de la notification navigateur et de l'accusé de lecture. Les diagnostics à distance, le Web Push avec l'application fermée sur appareil et l'interruption avec microphone physique restent à vérifier.

Intégrations de recette sans AWS : 85 tests réussis en local avec les dépendances Web Push optionnelles et recette Chrome réussie. Couvre la préparation de routes IA à coût calculé, la relecture par deux fournisseurs simulés, le briefing et le brouillon, l’expiration et la révocation d’une session, le diagnostic demandé par le propriétaire et traité par un processus agent, et le contrôle d’un rapport candidat. Les vérifications natives du workflow sur Mac et Windows ont également passé sur la première révision de ce lot. Les sessions, agents et comptes de cette recette sont fictifs. Aucun service payant appelé.

Lot calendrier et suivi : 93 tests locaux réussis avec les dépendances facultatives, et recette Chrome réussie. Le test CalDAV utilise le vrai analyseur iCalendar sur une réponse WebDAV fictive. Les tests Outlook couvrent le suivi après redémarrage, la rotation des fils, la déduplication des retards et leur clôture sur un résultat simulé. Les rappels Microsoft et iCloud sont testés en double passage. Les comptes distants n’ont pas été contactés.

Mémoire par sens et alertes vocales : 97 tests locaux réussis avec les dépendances facultatives, et recette Chrome réussie. La recherche et l'arbitrage passent par le dialogue HTTP de recette. Les vecteurs sont simulés. Le test vérifie l'absence de notes professionnelles dans les lots personnels. L'annonce vocale utilise une politique testée, et une voix installée sur le matériel reste à contrôler. Aucun modèle distant, compte réel ni service AWS appelé.

Budgets par fournisseur et suivi par usage — 99 tests locaux réussis (18 JavaScript et 81 Python). Deux connexions concurrentes testent le refus de la réservation qui aurait dépassé le plafond. La recette HTTP couvre les répartitions dialogue, comparaison et collaboration avec des réponses de fournisseurs simulées. Les montants réellement facturés restent à rapprocher des relevés des fournisseurs.

Coûts par mission — 100 tests locaux réussis (18 JavaScript et 82 Python), ainsi que la recette Chrome. Les vérifications HTTP couvrent le rejet d’une référence inconnue avant réservation et l’attribution d’un dialogue et d’une collaboration à la même mission. Le registre conserve charges et réservations après réouverture. Les fournisseurs de la recette sont simulés.

Alertes budgétaires — 101 tests locaux réussis (18 JavaScript et 83 Python), ainsi que la recette Chrome. Les tests vérifient l’alerte privée en HTTP, la conservation de la lecture après réouverture, la déduplication sous deux vérifications concurrentes et la différence entre le budget mensuel et le budget cumulé des essais. Aucun compte distant de facturation ou de notification n’a été utilisé.

Ventilation par connecteur IA — 101 tests locaux réussis (18 JavaScript et 83 Python), et recette Chrome réussie. La recette HTTP compare les charges des connecteurs simulés. Le test de repli vérifie la séparation des réservations incertaines et des charges réglées. La migration SQLite conserve les montants des anciens enregistrements sans attribution de connecteur. Aucun appel payant exécuté.

Rapprochement des coûts — 103 tests locaux réussis (18 JavaScript et 85 Python), et recette Chrome réussie. La commande réelle est lancée sur une base SQLite temporaire et un relevé fictif. Elle signale un écart, une réservation et un relevé manquant, puis confirme la concordance après règlement. Le test vérifie que la première lecture conserve la base à l’identique. Aucun relevé réel ni appel payant utilisé.

Diagnostic hôte — 105 tests locaux réussis (18 JavaScript et 87 Python). Le test démarre un vrai serveur HTTP de recette et vérifie sa santé, la base créée et le volume. Un deuxième test exécute la commande sur un dossier temporaire et vérifie le code d’échec en cas de base absente et de seuil disque impossible, sans créer de fichier SQLite. Aucun service AWS utilisé.

Surveillance périodique — 106 tests locaux réussis (18 JavaScript et 88 Python). Cinq processus distincts simulent un état sain, deux échecs identiques et deux rétablissements identiques. Le fil conserve une alerte d’échec et une alerte de rétablissement. Aucun service AWS utilisé.

Retour arrière automatisé — exercice réussi en local sur une archive Git réelle. Après sauvegarde, une note ajoutée à la source reste absente de la restauration. Le serveur restauré peut écrire dans sa propre copie, sans modifier la source ni la sauvegarde. Tous les échanges utilisent SQLite et HTTP sur la boucle locale avec des données fictives.

JAR-001 — recette Chrome réussie sur Mac avec fenêtres portrait et paysage. Le test compare les images du canvas avant et après animation, puis vérifie la stabilité en mouvement réduit et son changement d’état hors connexion. Un rapport simulé passe par 50 % et atteint l’état de réussite. Chrome lit un WAV de recette et affiche les sous-titres pendant la lecture. La sortie audio du navigateur de test est coupée. La perception sonore sur les appareils cibles et la recette sur iPhone, iPad et Windows restent ouvertes.

Synchronisation JAR-002 — 107 tests locaux réussis et recette Chrome réussie. Après création d’une mission, une deuxième session authentifiée lit son état et sa référence. Chrome vérifie qu’une alerte ajoutée via une autre requête et le tour de conversation correspondant arrivent dans les panneaux ouverts. Le test utilise un serveur local unique et des clients HTTP de recette.

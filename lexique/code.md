# Fiche : code, bug, automatisation
Chaque ligne se lit ainsi : si le besoin est là, ce procédé, pour cet effet. Et quand s'en passer.

| Besoin | Procédé | Ce que ça change | Ne pas l'employer si |
|---|---|---|---|
| Quelque chose « ne marche pas » | étapes pour reproduire, résultat attendu et résultat obtenu | on répare la vraie panne | création neuve |
| Réparer pour de bon | recherche de la cause racine (root cause) avant toute modification | le bug ne revient pas ailleurs | panne d'urgence : contourner, puis le dire |
| « Sans tout casser » | plus petit changement possible, tests de non-régression | le reste continue de marcher | réécriture demandée |
| Du code existant à modifier | suivre le style et la structure en place | le changement s'intègre | projet vide |
| Du code « plus propre » | refactorisation à comportement constant (refactoring) | plus lisible, même résultat | fonction encore changeante |
| Un code trop lent | mesurer d'abord (profiling), puis corriger le point le plus coûteux | on n'optimise pas au hasard | lenteur non constatée |
| Des données qui viennent d'ailleurs | validation des entrées, gestion des erreurs aux frontières | une donnée fausse ne casse rien | calcul interne sûr |
| Une tâche répétée | script rejouable sans dégât (idempotent), essai à blanc (dry run) | on peut relancer sans crainte | action unique |
| Des mots de passe ou des clés | variables d'environnement, jamais dans le code | rien ne fuite en le partageant | toujours utile |
| Savoir si c'est fini | commande de vérification et résultat attendu | une preuve, pas une promesse | simple explication |

**La question décisive :** que doit-il se passer exactement, et que se passe-t-il aujourd'hui ?
**Pièges :** proposer la solution dans le prompt ; inventer la version, le langage ou le message d'erreur ; ajouter une dépendance pour trois lignes ; masquer une erreur au lieu de la traiter.

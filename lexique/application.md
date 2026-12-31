# Fiche : application ou logiciel
Chaque ligne se lit ainsi : si le besoin est là, ce procédé, pour cet effet. Et quand s'en passer.

| Besoin | Procédé | Ce que ça change | Ne pas l'employer si |
|---|---|---|---|
| « Simple », « facile » | une tâche principale par écran, divulgation progressive (progressive disclosure) | l'essentiel d'abord, les options ensuite | outil d'expert très dense |
| Des écrans qui peuvent être vides ou en panne | états vide, chargement, erreur et succès | l'utilisateur n'est jamais bloqué sans explication | toujours utile |
| Peur de se tromper | annulation (undo) plutôt que confirmation | on ose agir sans fenêtre à chaque clic | action vraiment irréversible : confirmer |
| Une impression de rapidité | retour immédiat, mise à jour optimiste (optimistic UI) | l'action semble instantanée | paiement, données sensibles |
| Utilisable avec un mauvais réseau | données locales d'abord (offline first) | l'application marche partout | service uniquement en direct |
| Des notifications | regroupement (batching), heures calmes | on informe sans harceler | alerte de sécurité |
| Des comptes ou des données personnelles | collecte minimale, moindre privilège (least privilege) | moins de risques en cas de fuite | toujours utile |
| Une première version | tranche verticale (vertical slice) : une fonction complète de bout en bout | quelque chose de vrai à essayer vite | refonte d'un outil existant |
| Des usages variés | clavier, lecteur d'écran, contraste WCAG 2.2 AA | utilisable par tous | toujours utile |
| Vérifier que c'est fini | critères d'acceptation (acceptance criteria) | « terminé » veut dire la même chose pour tous | brouillon d'idée |

**La question décisive :** quelle est la seule chose que l'utilisateur doit réussir, et sur quel appareil ?
**Pièges :** imposer un compte sans besoin ; choisir une technologie à la place de la personne sans le dire ; ajouter tableau de bord, chat ou abonnement non demandés ; oublier ce qui se passe quand rien ne marche.

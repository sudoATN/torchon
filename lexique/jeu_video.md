# Fiche : jeu vidéo
Chaque ligne se lit ainsi : si le besoin est là, ce procédé, pour cet effet. Et quand s'en passer.

| Besoin | Procédé | Ce que ça change | Ne pas l'employer si |
|---|---|---|---|
| Un jeu « nerveux », agréable en main | tolérance de saut (coyote time), mémoire des touches (input buffering) | le joueur ne sent plus de touche « ratée » | jeu au tour par tour |
| Des coups qui ont du poids | arrêt sur impact (hit stop), légère secousse de caméra (screen shake) | chaque impact se sent | jeu calme, joueurs sensibles au mouvement |
| Une difficulté mal réglée | courbe de difficulté, réglages réunis dans une table | on équilibre sans toucher au code | histoire sans défi |
| Donner envie de rejouer | boucle de jeu (core loop) : agir, être récompensé, progresser | chaque partie a un but clair | jeu très court à finir une fois |
| Que l'on comprenne sans tutoriel | apprentissage par le niveau (teaching through level design) | on apprend en jouant | règles impossibles à montrer |
| Des ennemis crédibles | machine à états (state machine), attaques annoncées (telegraphing) | le joueur lit l'attaque et perd sans se sentir trahi | décor sans adversaire |
| Un sol mouillé ou un lac qui reflète | réflexion plane (planar reflection) | le décor s'y voit vraiment ; coûte presque un second rendu | surfaces courbes, petits appareils |
| Une ambiance de lumière « réaliste » | lumière clé, brouillard volumétrique, occlusion ambiante, étalonnage | profondeur et heure du jour lisibles | style plat ou pixel art |
| Plusieurs joueurs en ligne | serveur qui décide (server authoritative) | la triche devient bien plus difficile | jeu solo |
| Un jeu qui rame | budget par image, niveaux de détail (LOD), réemploi d'objets (object pooling) | fluidité stable | prototype jetable |

**La question décisive :** quelle est l'action que le joueur répète le plus, et sur quelle machine joue-t-il ?
**Pièges :** empiler les fonctions avant que l'action principale soit amusante ; promettre un « monde ouvert » pour une idée simple ; ajouter boutique ou multijoueur sans demande ; copier un jeu connu au lieu de nommer ce qui y plaît.

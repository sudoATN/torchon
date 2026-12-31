# Le savoir du directeur
Un fichier par métier, en français ici et en anglais dans `en/` (mêmes lignes, même ordre : les tests le vérifient).
Le métier est trouvé par le code quand un mot est net, sinon par l'IA déjà allumée (`cerveau/aiguiller.py`). Le choix des conseils se fait toujours sans IA.
- `REGLE`, `PUBLIC`, `COEUR`, `SEUILS`, `METHODE`, `PIEGES`, `RELIRE` : paragraphes du Masterclass. `SEUILS` = ce qui se mesure. `METHODE` = l'ordre de travail.
- `? mots` : la ligne suivante n'est prise que si le message contient ces mots (minuscules, sans accents). `*` devant : prise aussi par défaut en Masterclass. ` ! mots` : jamais si la personne a interdit cela. ` !! mots` : jamais si le message contient ces mots.
- `C` : la phrase du niveau Carré. `M` : la suite, ajoutée en Masterclass.
- `Q mots :: question` : question posée seulement si le message ne contient pas déjà ces mots.
- `rien.que.ce.mot` : déclencheur qui ne correspond jamais (la ligne ne sert que par défaut).
Attention aux débuts de mots : `vendre` reconnaît aussi « vendredi ». Écrire `vendre\b`.

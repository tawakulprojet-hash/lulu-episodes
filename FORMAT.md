# Format d'un épisode (episodes/episode_NN.json)

```
{ "number": 3, "title": "...", "seed": 3, "gap": 0.4,
  "lines": [ {ligne}, ... ] }
```
Ligne : `{"who": "lulu|titou|maman|prof|papa|narr", "scene": "...", "stage": 0, "text": "...", "song": false, "sfx": [{"at":0.5,"k":"pop"}], "props": [...], "cast": [...]}`

- **Voix** : `who` choisit la voix (Lulu aiguë, Titou, Maman, prof, papa grave, narr). `song: true` = chanson (sous-titre « Chanson », ♪, danse). Chansons TOUJOURS originales (jamais de paroles existantes).
- **Scènes** : `title` (carte titre/fin, champs `title`, `subtitle`, `chars`), `kitchen` et `living` (voir scenes_lulu.py, pilotées par `stage`), `garden`, `beach`, `classroom`, `bedroom` (génériques : `cast` + `props`).
- **Props** (`{"k","x","y","from"}`, visibles quand `stage >= from`) : ball, flower, butterfly, bird, star, heart, rainbow, sandcastle, crab, shell, fish, balloon, book, umbrella.
- **cast** : `{"n":"lulu","x":340,"f":1,"acc":null|"hat"|"apron"|"glasses"|"scarf","wave":true}` ; sinon distribution par défaut.
- Options de ligne : `"count": 5` (compteur 1..5 à l'écran), `"confetti": true`.
- **SFX** : pop, poof, ding, tada, blow, whoosh, boing.
- Premier et dernier plan : scène `title` (narrateur annonce « Épisode <nombre en lettres> : <titre> », la fin dit « À demain »).
- Durée visée 60–90 s, 14 à 20 lignes, texte simple pour 2–5 ans, bienveillant, aucune violence, aucune marque.

# Style 3D (depuis l'épisode 10)
- Personnages et décors 3D pré-calculés dans `engine/assets3d/` (refaits avec `engine/build_assets.py`, seulement si on change un personnage ou un décor).
- `kitchen` et `living` s'utilisent comme les autres décors, avec `cast` et `props` (les animations gâteau/four liées à `stage` n'existent pas en 3D). Seuls les personnages lulu, titou, maman, papa, prof existent.
- Intonation automatique d'après le texte : écrire des questions (?), des surprises (« Oh ! », « Waouh ! », « Regarde ! ») et de la joie (« Oui ! », « Merci ! ») variées.
- Terminer par une morale dite par un personnage, puis la carte « À demain ! » (le moteur ajoute « Abonnez-vous ! » s'il manque).

# Chaîne de fabrication
1. `git pull`, lire `state.json` (`next_episode`).
2. Écrire `episodes/episode_NN.json` (nouvelle histoire, sujets variés : saisons, métiers, couleurs, chiffres, animaux, émotions, sommeil, politesse…).
3. `pip install --break-system-packages kokoro-onnx soundfile cairocffi praat-parselmouth opencv-python-headless pillow` ; modèles Kokoro depuis GitHub releases (thewh1teagle/kokoro-onnx, model-files-v1.0) dans `engine/models/`.
4. `python3 engine/lulu3d.py episodes/episode_NN.json videos/episode_NN.mp4` (rendu 3D, obligatoire ; ne plus utiliser `lulu_engine.py` seul, qui fait l'ancien dessin 2D).
5. Vérifier : durée 55–95 s, volume moyen ≈ -19 dB, quelques images (ffmpeg) sans défaut.
6. Mettre à jour `state.json` (+1), commit, push sur main.
7. Windsor `youtube_upload_video` (compte de la chaîne **Le Monde de Lulu**, `made_for_kids: true`) depuis `https://raw.githubusercontent.com/tawakulprojet-hash/lulu-episodes/main/videos/episode_NN.mp4`.

# Cycle quotidien (1 envoi YouTube par jour, plan gratuit Windsor)
`state.json` : `next_episode` (numéro de la prochaine histoire à écrire), `pending_upload` (épisodes déjà fabriqués dans `videos/` mais pas encore envoyés), `uploaded`.
Chaque jour : (A) envoyer le plus ancien épisode de `pending_upload` (public, made_for_kids true), le retirer de la liste et l'ajouter à `uploaded` ; (B) fabriquer l'épisode `next_episode` pour le lendemain, l'ajouter à `pending_upload`, incrémenter `next_episode`, commit + push.
Si l'envoi échoue (quota), ne rien retirer de `pending_upload`.

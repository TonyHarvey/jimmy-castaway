# 3D art for Jimmy Castaway

Everything in the game is modelled in code and rendered with Blender's Cycles through the `bpy` Python package. Nothing here needs the Blender app.

- `sdf.py`, `jimmy.py`: the modelling tools, and Jimmy's head, skin, hair and cloth.
- `figure.py`: a figure that takes the game's own pose angles (`poses.json`, exported from `pose()` in the game).
- `sprites.py`: renders a figure in every pose, with a blink frame and a cast shadow for each way he can face.
- `acts.py`: the acting between and inside the poses (sets `jimmyact`, `jimmyxact`, `guest-<name>act`): in-between poses, weight shifts, glances, nods and shrugs.
- `film.py`: packs the flowing movements (sets `jimmyflow`, `jimmyxflow`, `guest-<name>flow`) as short AV1 films, one per movement and light. `movements.py` puts them into the game's asset files. The rendered films are not in this repository, only the finished files.
- `stage.py`, `scene.py`: the island, palm, sea and clouds, by day, dusk and night.
- `clouds.py`, `sky.py`: the drifting clouds, high cloud, Milky Way and moon (`pack.py RAWDIR out sky` packs them).
- `cinema.py`: a test only, not part of the game: one 8-second campfire scene, path traced as a whole. `cinema/` holds its painted sky and the finished film.
- `farm.py`: runs on the PC with the graphics card and renders whatever job files appear in `queue/`.
- `render_all.py`: runs the main sets and packs the result into `out/` as WebP and JSON. `build.py` turns `out/` into the game's asset files.

    pip install bpy==5.3.1 numpy scipy scikit-image pillow
    SPPX=4 JOBS=3 python render_all.py RAWDIR jimmy jimmyx day dusk night

It uses an NVIDIA card through OptiX when there is one, otherwise the CPU (much slower; set `Q=.5 SPPX=.3` for a draft).

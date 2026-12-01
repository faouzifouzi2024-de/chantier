# PREVENTIS — site de prévention BTP

Site vitrine premium pour une organisation de prévention du bâtiment et des travaux publics,
avec **6 clips de prévention verticaux de 6 secondes** intégrés.

Inspiration éditoriale : univers institutionnel de l'OPPBTP (OPP BTP) — photographie de chantier,
beaucoup de blanc/noir profond, typographie display, accents chauds. Marque, textes et chiffres
sont fictifs (démonstration).

## Stack

**HTML5 + CSS3 + JavaScript vanilla.** Aucun framework, aucune dépendance, aucun build :
ouvrez `index.html` ou servez le dossier.

## Structure

```
index.html                  page unique, 9 sections
assets/css/style.css        design system (tokens), animations, responsive
assets/js/main.js           reveal, parallaxe, tilt 3D, compteurs, carrousel, lightbox vidéo
assets/fonts/               Sora, Inter, Bebas Neue (auto-hébergées)
assets/img/                 photographies 1536x1024 + posters des clips (9:16)
assets/videos/              clips MP4 verticaux 720x1280, H.264 + AAC, 6 s
scripts/make_videos.py      générateur des clips (Pillow + ffmpeg)
```

## Publication (GitHub Pages)

Le site est publié depuis la branche `main` du dépôt
<https://github.com/faouzifouzi2024-de/chantier> via GitHub Pages.

Activation (une seule fois, depuis votre compte) :

1. Ouvrir <https://github.com/faouzifouzi2024-de/chantier/settings/pages>
2. **Build and deployment** → **Source** : *Deploy from a branch*
3. **Branch** : `main` — dossier `/(root)` → **Save**
4. Le site est en ligne sous une minute :

```
https://faouzifouzi2024-de.github.io/chantier/
```

Aucune autre action ensuite : chaque `git push` sur `main` met le site à jour.
Le fichier `.nojekyll` est présent pour que tous les dossiers `assets/` soient servis tels quels.

Le site étant 100 % statique (HTML/CSS/JS + MP4), il fonctionne aussi tel quel chez
Netlify, Vercel, Cloudflare Pages, OVH ou dans un simple `public_html`.

## Lancer le site en local

```bash
python3 -m http.server 8080
# → http://localhost:8080
```

## Régénérer les clips

Prérequis : Python 3, `pillow`, `numpy`, `imageio-ffmpeg` (ffmpeg fourni).

```bash
python3 -m venv .venv && .venv/bin/pip install pillow numpy imageio-ffmpeg
.venv/bin/python scripts/make_videos.py            # les 6 clips
.venv/bin/python scripts/make_videos.py harnais    # un seul clip
```

Chaque clip est produit à `assets/videos/<slug>.mp4` avec sa vignette 9:16 générée dans
`assets/img/posters/`. Les textes (risque, accroche, sous-titre) se modifient dans la liste
`CLIPS` en haut du script.

## Fonctionnalités

- **Animations CSS** : révélation par masque, parallaxe, Ken Burns, halo qui suit la souris,
  inclinaison 3D des cartes, compteurs, effet « sheen » sur les visuels.
- **Lightbox vidéo** accessible : `Échap` ferme, `←/→` change de clip, `Espace` lecture/pause,
  focus piégé, pause automatique à la fermeture.
- **Respect de `prefers-reduced-motion`** : toutes les animations sont neutralisées.
- **Responsive** mobile-first (grilles fluides, menu plein écran, formats vidéo adaptés).

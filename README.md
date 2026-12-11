# Shakhaowat Ullah Tamzid

Portfolio site of Shakhaowat Ullah Tamzid, brand and creative strategist in Dhaka.

## Editing the site

Open **/admin/** on the live site (`https://shakhaowatsktch-glitch.github.io/shakhaowat-ullah-tamzid/admin/`) and choose **Sign In Using Access Token**. Every save is a commit to this repository; GitHub Actions rebuilds the site and it is live in about a minute.

- All text, images, case studies, notes, navigation, footer and SEO fields live in `content/` as JSON.
- Images uploaded in the editor go to `img/uploads/`. The build makes WebP copies (800 and 1600 px) automatically.

## How it is built

`build.py` reads `content/` and writes the static site to `_site/` (`python3 build.py --local` for a local preview; needs `pip install pillow`). `.github/workflows/deploy.yml` runs it on every push to `main` and publishes to GitHub Pages.

No server, no database, nothing to patch. The editor (Sveltia CMS, MIT licence) is a single script in `admin/`.

Photos: AFrame and portrait are the owner's own; other stock photos from Pexels (free licence).

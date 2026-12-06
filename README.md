# krwenholz.com

The location for all things Kyle Wenholz.

The gracious folks at Github let me use their servers.
Awesome!

This site is built with [Hugo](https://gohugo.io/) and deployed to GitHub Pages.

## Development

To run the site locally:
```bash
hugo server
```

To build for production:
```bash
hugo --minify
```

## How the pieces fit

- **Look and feel**: `assets/css/site.css`. Colours are Base16 slots, so a new
  palette is one block of variables. `assets/js/site.js` has the palette
  picker and the scroll-driven run on the home page.
- **The home page map**: `data/loop.json`, drawn by
  `layouts/partials/loop-map.html`. It's generated once from OpenStreetMap and
  USGS elevation data by `tools/map/build_map.py` (see the top of that file
  for how to run it); only re-run it to change the route or the map.
- **About this page**: `content/about-this-page/index.md`, shown at the
  bottom of the home page.
- **Home page career timeline**: `data/career.yaml`. Update it when the resume
  changes (about once a year).
- **Resume PDF**: pulled from
  [krwenholz/Resume](https://github.com/krwenholz/Resume) at build time and
  published at `/resume.pdf`, so a new PDF there shows up on the next build.
- **"Lately on GitHub"**: fetched from the public GitHub events API at build
  time. The Publish workflow rebuilds daily to keep it fresh. If the API can't
  be reached the section is skipped.
- **krw.dev**: mirrors this repo via the sync job in
  [krwenholz/krw.dev](https://github.com/krwenholz/krw.dev).

Enjoy the site, and you can even copy my config files
for your amusement and learning.

# Credit #
Not sure where to put these yet (still finding the footer), so here is some
credit to sites who helped make these pages what they are:
http://lea.verou.me/css3patterns/
http://www.colourlovers.com/palette/154705/Panda_vs_Bamboo

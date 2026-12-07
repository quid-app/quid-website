# Quid website

Static site for quidapp.co.uk, served by the Cloudflare Worker `quid-site` (see `wrangler.jsonc`): `go.js` handles the /go/<code> QR links, everything else is these files. Deploy with `npx wrangler deploy`; never deploy the files without `go.js`.

Edit the HTML files directly, except `deals/*.html`: the deal category pages are built from the cards in `deals.html`. After editing `deals.html`, run `python3 scripts/build_deal_pages.py` and commit the pages it writes (`--check` fails if they are out of date). Content built but not shown yet sits in a `<template data-flag="...">` and appears when that flag is set to true in `window.QUID_FLAGS` near the top of `deals.html`. New blog posts follow `BLOG-PLAYBOOK.md`. Pushes to main deploy through the "Deploy to Cloudflare" workflow once the Cloudflare secrets are set. `index.html` is the home page; the `quid-*.html` files are the animated demos embedded as iframes.

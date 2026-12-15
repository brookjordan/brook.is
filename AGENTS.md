# brook.is

Reaction GIF site served at https://brook.is by Netlify, which deploys `build/` from `master` using
settings held in the Netlify UI (there is no config file in the repo). Each emotion is `src/__gifs/<emotion>.gif`;
`npm run build` generates its page, JPEG, small GIF and videos under `build/`, skipping any output that
already exists. Commit the generated `build/` files with the source GIF. The build rewrites `.nvmrc`
to the running Node version; revert that unless the change is intended.

The build can exit before the last emotion's `index.html` is written. If `build/<emotion>/` lacks one,
run `EMOTION=<emotion> BASE_URL=https://brook.is node build-page.js`.

## Shipping

<!-- ship-block v1: checked by ~/.bin/scripts/repo-ship-check.py -->
- Remote: `origin` at `git@github.com:brookjordan/brook.is.git`
- Default branch: `master`
- Push: `git push origin HEAD`
- Check: `npm run build`
- CI: none
- Verified: 2026-12-15

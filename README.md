# Kodi / LibreELEC add-ons

A Kodi add-on repository. Add-ons are installed and auto-updated from inside Kodi.

## Install the repository in Kodi / LibreELEC
1. Download [`repository.nallavan-1.0.0.zip`](https://raw.githubusercontent.com/NallavanVallavan/kodi-addons/refs/heads/main/repo/zips/repository.nallavan/repository.nallavan-1.0.1.zip).
2. Kodi: **Add-ons -> Install from zip file** (allow unknown sources if asked) and pick the zip.
3. **Add-ons -> Install from repository -> Nallavan Add-ons**, then choose an add-on.

## Add-ons
| Add-on | Description |
|---|---|
| `screensaver.panchangam` | Live Hindu panchangam clock with sankalpam. Works as a screensaver, or open it on demand from Program add-ons, which also has a "Use as screensaver" toggle. |

## Adding or updating an add-on
1. Put the add-on in a top-level folder named exactly like its add-on id, and bump `version` in its `addon.xml` when releasing.
2. Run `python tools/build_repo.py`, then commit the regenerated `repo/` folder and push.
Kodi picks up new versions on its next repository refresh.

## License
MIT (see LICENSE). The Panchangam Clock text images use Noto Sans (SIL OFL 1.1).

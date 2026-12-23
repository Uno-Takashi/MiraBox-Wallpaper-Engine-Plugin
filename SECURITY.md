# Security policy

Please report a security problem privately through
[GitHub's private vulnerability reporting](https://github.com/Uno-Takashi/MiraBox-Wallpaper-Engine-Plugin/security/advisories/new)
instead of a public issue. Expect a first answer within a week.

The plugin runs locally as the signed-in user. It opens no network port and makes no network request: it connects
to MiraBox Stream Dock's local WebSocket only (a Workshop page is opened by Stream Dock in the browser when you ask
for it). It starts Wallpaper Engine's own executable with an argument list (never a shell, never without a running
Wallpaper Engine) and only with the commands of its allow-list; it reads Wallpaper Engine's files read-only, drops
the mobile pairing secret while parsing `config.json`, treats Workshop titles and previews as untrusted (plain text,
size limits, decompression-bomb limits, previews only from the wallpaper's own folder), changes only Wallpaper
Engine's own audio sessions, needs no credentials and no elevation, and keeps the user's name out of its log.

Release builds are made by GitHub Actions from tagged commits; each release lists the SHA-256 of its files and
carries build provenance attestations.

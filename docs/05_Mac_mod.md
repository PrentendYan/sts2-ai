# 05 SpireAdvisor Mac Package (11-30)

## What it is

- SpireAdvisor is a third-party open-source in-game AI advisor mod for STS2 (MIT, (c) YuuLuo, https://github.com/YuuLuo/spire-advisor). It shows AI recommendations in real time (HUD + highlights); recommendations come from a spirenet model running locally.
- Upstream ships a Windows build only. This is an unofficial macOS repackage (not publicly released) for the Steam version of STS2 v0.114.0 on macOS.
- Based on SpireAdvisor v1.6.2, source commit 909ead3a0c821578c0c9d291bd1d75ad1b965ed4; the model is spirenet v2.1 (6 characters).

## Files in this repository

| Path | Contents |
|---|---|
| mod/dist/SpireAdvisor-mac-v1.6.2b-STS2-v0.114.0.zip | Final package (v1.6.2b; sha256 6c72c75fcba16824989e420ed40a4fd095ba5147f055c80c7a17ee86971b0481, about 912 KB). The older v1.6.2 zip is not included |
| mod/packaging/ | The parts of the package written for this project: install_mac.sh, uninstall_mac.sh, verify_weights.sh, INSTALL_Mac.md, NOTICE.txt, two LICENSE files, SpireNet-SHA256SUMS.txt |
| mod/patches/01-infer-human-deviation-robust.patch | Patch to server/infer.py: when the player does not follow the AI recommendation and the tracker cannot replay that action, reset the tracker instead of raising an exception |
| mod/patches/02-requirements-intel-mac-numpy1.patch | Pin numpy < 2 on Intel Macs |
| mod/src/mod/ | C# source of the SpireAdvisor mod (the mod/ directory from upstream commit 909ead3) and SpireHost sync sources (HostSrc, with SOURCES.sha256); no dlls |
| mod/tools/Publicizer/ | Source of a small build-time tool that "publicizes" the game assembly (at runtime the game loads its own sts2.dll) |

Package contents (summary of NOTICE.txt): SpireAdvisor.dll is compiled from the upstream mod/ sources with dotnet SDK 9.0.318, Release; server/ and vocab/ are the upstream files (plus the two patches above); spirenet weights are not in the package and must be downloaded from the v2.1 release; no game files are included.

## Installation (summary of mod/packaging/INSTALL_Mac.md)

1. Requires macOS + the Steam version of STS2 v0.114.0 (public-beta branch), about 1.5 GB of disk, and an internet connection on first launch to install Python and PyTorch automatically.
2. Unzip, then run `sh install_mac.sh` in Terminal (pass the .app path as an argument if the game is not in the default location).
3. Download `*-ema.pt` for the characters you want from https://github.com/YuuLuo/spirenet/releases/tag/v2.1, put them in `~/Library/Application Support/SpireAdvisor/models/`, and run `sh verify_weights.sh`.
4. Launch the game and choose to load mods. Hotkeys F6-F11 (highlights / HUD / autoplay, etc.; F9 / F10 off by default).
5. Uninstall: `sh uninstall_mac.sh`.

## Building from source (requires your own game files)

See mod/src/mod/refs/README.md: copy GodotSharp.dll and 0Harmony.dll from your local game install, plus sts2.publicized.dll generated with Publicizer, into refs/, then run `dotnet build`. These game files are not in the repository.

## Known issues (from the install guide)

- Some models fail to load on Apple GPUs (mps); CPU inference is the default.
- Turning on autoplay (F10) at the main menu immediately continues an unfinished save.
- Re-run install_mac.sh after each game update.

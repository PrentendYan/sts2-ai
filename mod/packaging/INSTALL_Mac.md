# SpireAdvisor for Mac: Installation Guide (Slay the Spire 2 AI Advisor)

The AI shows recommendations in game in real time (HUD + highlights). The model is SpireNet v2.1 (6 characters). Inference runs locally on your machine; no data is uploaded.

## 1. Requirements
- macOS + the Steam version of Slay the Spire 2 **v0.114.0** (select the public-beta branch in Steam; the mod will not work with other versions)
- About 1.5 GB of disk (Python + PyTorch about 1 GB, weights about 75 MB per character)
- Internet connection on first launch (Python and PyTorch are installed automatically, about 5-15 minutes)
- No need to install Python yourself: if Python 3.10-3.13 is not found, a standalone Python 3.11 is downloaded to `~/.spireadvisor/`

## 2. Install the mod
1. Unzip the package, open Terminal, and change into the extracted folder (type `cd `, drag the folder into the Terminal window, press Return)
2. Run: `sh install_mac.sh`
   - If the game is not in the default Steam location: `sh install_mac.sh "/your/path/SlayTheSpire2.app"`
   - The mod is installed to `SlayTheSpire2.app/Contents/MacOS/mods/SpireAdvisor/`
   - If you see "cannot write to app": open System Settings > Privacy & Security > App Management, enable Terminal, and run it again

## 3. Add the weights
1. Open https://github.com/YuuLuo/spirenet/releases/tag/v2.1 and download `*-ema.pt` for the characters you want to play (or all 6)
2. Put them in `~/Library/Application Support/SpireAdvisor/models/` (created by the install script; in Finder press Cmd+Shift+G and paste the path)
3. Verify: `sh verify_weights.sh`; every file must show `OK`. If a file shows `BAD`, download it again
4. Keep only one file per character; the model switches automatically to match the current character

## 4. Play
1. Launch the game from Steam; on first launch it asks whether to load mods, choose to load (restart once if prompted)
2. The mod starts the inference server in the background. The first time it installs the environment and the HUD shows progress; wait until it shows connected
3. Start a run; the HUD shows the AI recommendation and cards / options are highlighted

## 5. Hotkeys (hold fn on a MacBook)
| Key | Action |
|---|---|
| F6 | Toggle highlights |
| F7 | Compact / detailed HUD |
| F8 | Show / hide HUD |
| F9 | Click the AI's top choice once (off by default; enable it in F11 first) |
| F10 | Toggle autoplay (off by default) |
| F11 | Settings menu (switch model, language, enable F9, etc.) |

You can ignore the AI's recommendation and choose yourself: it re-evaluates the current state at every step.

## 6. FAQ
- **HUD does not appear**: make sure the game is v0.114.0, you chose to load mods, and the folder is `.../Contents/MacOS/mods/SpireAdvisor/` (with `SpireAdvisor.dll` directly inside)
- **Always shows "no model"**: the weights are in the wrong place or failed verification; see step 3
- **Stuck installing the environment**: check the log `~/Library/Application Support/SpireAdvisor/server_bootstrap.log`; on a poor connection, launch a few more times and the script will try other mirrors
- **Start the server manually to see errors**: run `sh "<app>/Contents/MacOS/mods/SpireAdvisor/server/start_server.sh" --models-dir "$HOME/Library/Application Support/SpireAdvisor/models"` in Terminal; `listening on tcp://127.0.0.1:47800` means it is working
- **Intel Mac**: if the server reports a numpy error, run `~/.spireadvisor/venv/bin/python -m pip install "numpy<2"` in Terminal and restart the game
- **Mod gone after a game update**: run `sh install_mac.sh` again; weights and settings are stored outside the app and are kept
- **JSON errors in the game log**: the game scans the mod's vocabulary json files as mod manifests; safe to ignore
- **Black screen / unresponsive after launch**: usually the Steam client has been running too long and is stuck, unrelated to the mod (it happens with all mods disabled too). Quit Steam (menu bar Steam -> Quit Steam), reopen it, then launch the game
- **Clicks in the game do nothing**: click the game window first to bring it to the front; clicks do not reach the game while another window covers it
- **"Model failed to load (torch.int64)" after switching characters**: some models fail to load on Apple GPUs (mps); the install script sets CPU by default (`"server_device": "cpu"`), and CPU inference is fast enough
- **Save files**: if you turn on autoplay (F10) at the main menu and there is an unfinished save, it will "Continue" that run and play it for you (it may even abandon the run). If you want to finish a save yourself, enter the run first and then press F10
- **Uninstall**: `sh uninstall_mac.sh`; for a full cleanup also delete `~/Library/Application Support/SpireAdvisor` and `~/.spireadvisor`

## 7. Fair play
- The model reads only information visible on the player's screen (not draw pile order, random seed, or unrevealed content), and does not modify saves or RNG
- By default it only gives advice; F9 / F10 are off by default and must be enabled by you
- In multiplayer, follow the room's rules

## 8. License
SpireAdvisor and SpireNet are both MIT licensed (author YuuLuo); see `LICENSE-*.txt` and `NOTICE.txt`. This package contains no game files and no model weights.

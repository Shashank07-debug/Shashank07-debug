# Setup (about 10 minutes)

1. **Create the magic repository.** On GitHub create a new *public* repo named exactly `Shashank07-debug` (same as your username) and tick "Add a README file". GitHub shows "You found a secret!": this repo renders on your profile.
2. **Upload everything in this folder** to the repo root, keeping `.github/workflows/`, `scripts/`, `progress/`, `profile-3d-contrib/` and `assets/`. With git:
   ```bash
   git clone https://github.com/Shashank07-debug/Shashank07-debug.git
   cd Shashank07-debug
   # copy this folder's contents here, then:
   git add -A && git commit -m "animated profile" && git push
   ```
3. **Switch on the city.** Actions tab, enable workflows, open "GitHub-Profile-3D-Contrib", click Run workflow once (about a minute). It refreshes itself daily.
4. **Track your days.** Edit `progress/progress.json`:
   - `"done": {"2026-12-10": ["dsa", "spring"]}` marks blocks finished (keys: setup, dsa, spring, main, core, apps, extra)
   - `"dsa_counts"`: tasks you finished that day in your sprint tracker, e.g. `"2026-12-10": 7` (optional `"dsa_solved"` entries add problem names)
   - `"apps"`: number of applications sent
   Commit it. The "Rebuild tracker" workflow regenerates all SVGs and the README within a minute.
5. **Preview locally (optional):** `python scripts/build.py` (or `TODAY=2026-12-20 python scripts/build.py` to preview a future day).

## The cache trick
GitHub caches README images hard. Every image link carries `?v=<hash>` and the hash changes whenever an SVG changes, so edits show up after the commit. If you ever edit an SVG by hand and see no change, bump the number by hand, commit the SVG first and the README second, then hard-refresh.

## Light touches
- Numbers inside the SVGs are baked at build time; the daily workflow keeps them current.
- Ask your AI assistant for tweaks: "make the loop faster", "move that card left", "add a scanner line".

# HyperFrames free cloud render — Codespaces + Actions

One repo, two free render paths for [HyperFrames](https://npm.im/hyperframes) video
compositions. **No GPU, no credit card.** Everything runs on GitHub's free tier.

| Path | What it is | Free allowance | Use it for |
|---|---|---|---|
| **Codespaces** | A full Linux VM + VS Code in the browser, provisioned from `.devcontainer/` | **120 core-hours/month** + 15 GB-month storage (GitHub Free, no card) | Building, previewing and iterating a composition interactively |
| **GitHub Actions** | A headless job that renders and uploads an MP4 artifact | **Unlimited** in a public repo; 2,000 min/month in a private repo | The final, unattended, repeatable render |

They share one account and one repo. Develop in Codespaces, produce in Actions.

---

## Go live (once)

```bash
gh auth login          # free GitHub account, no card needed
bash ~/hyperframes-cloud/go-live.sh
```

`go-live.sh` sets your git identity, commits this repo, creates
`hyperframes-render` on GitHub and pushes it. Then:

- **Codespace:** repo page → **Code → Codespaces → Create codespace on main**.
  First boot runs `.devcontainer/setup.sh` (FFmpeg + Chrome libs + `hyperframes`).
  In the terminal: `./render.sh project` → right-click `out/video.mp4` → **Download**.
- **Actions:** the first push already triggers a render (the workflow watches
  `project/**`). Open the **Actions** tab, wait ~2 min, download the
  `hyperframes-video` artifact. Or run it by hand:
  ```bash
  gh workflow run render -f project_dir=project -f quality=looks -f resolution=portrait
  gh run watch && gh run download -n hyperframes-video
  ```

---

## Free budget in plain numbers

- **Codespaces:** a 4-core box burns 4 core-h per hour → **~30 h/month**.
  Switch `hostRequirements.cpus` to `2` for ~60 h/month (slower per render).
  A 60 s 1080p "looks" render here is ~1–2 min, so that's hundreds of renders.
- **Actions (public repo):** effectively unbounded — a 60 s render is ~1–3
  runner-minutes and public-repo minutes are free. This is the workhorse; let it
  do the final renders so Codespaces quota stays for iteration.
- Delete the codespace when you finish — storage draws from the same quota.
  Recreating one later is one click.

Rough output: **~1,300–1,500 finished 1080p minutes/month** out of Codespaces
alone; unbounded via Actions.

---

## Bring your own composition

Put a HyperFrames project in any folder (here it's `project/`) and point at it:

```bash
./render.sh my-film                       # Codespaces / local
./render.sh my-film -q draft --start 0 --end 5    # 5s preview
QUALITY=delivery RESOLUTION=landscape ./render.sh my-film
```

The same flags pass through to `hyperframes render` (`-q draft|standard|looks|delivery`,
`--resolution`, `--start`, `--end`, `--workers`, `--format`, …).

> **Aspect ratio must match.** `portrait` = 9:16, `landscape` = 16:9,
> `square` = 1:1. Rendering a 16:9 composition at `portrait` fails. The bundled
> sample is **1080×1920 portrait**, so the default `portrait` works out of the box.

## Why `--no-browser-gpu`

Cloud machines have no GPU. Without it HyperFrames runs a ~180 s GPU probe before
falling back to software rendering, so both paths pass `--no-browser-gpu`. (A GPU
wouldn't help anyway — HyperFrames capture is CPU/Chrome-bound.)

---

## Layout

```
.devcontainer/          Codespaces dev VM (JSON + first-boot setup.sh)
.github/workflows/      Actions workflow: render + upload MP4 artifact
project/index.html      Brand-styled 1080x1920 sample composition (~4 s)
render.sh               Thin wrapper around `hyperframes render`
```

## Quotas, honestly

- GitHub Free Codespaces: 120 core-h + 15 GB-month, **no card** — usage blocks at
  the cap, it does not charge.
- Public-repo Actions: unlimited. Private-repo Actions: 2,000 min/month.
- The only hard cap is Codespaces' 120 core-h/month; Actions (public) removes the
  ceiling entirely.

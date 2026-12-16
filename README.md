# FM Analysis

**English** | [日本語](README.ja.md)

An interactive Football Manager save-file analytics dashboard built with Python, Streamlit, Plotly, and Apache ECharts. Inspect league tables, compare club performance (scatter plots, Savant-style percentiles, season trends), explore league-wide player styles, and open player percentile radar profiles.

---

## Step 1: Install `uv`

This project uses **[uv](https://docs.astral.sh/uv/)** to manage Python and all required libraries automatically. You do **not** need to install Python manually beforehand—`uv` will download the exact Python version required by this project (`3.14`).

See the official installation guide for full details:
- **[uv Installation Guide (macOS, Windows, Linux)](https://docs.astral.sh/uv/getting-started/installation/)**

### macOS (OSX)

Open the **Terminal** app and run one of the following commands:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Or, if you use [Homebrew](https://brew.sh/):

```bash
brew install uv
```

### Windows

Open **PowerShell** and run one of the following commands:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Or, using `winget`:

```powershell
winget install --id=astral-sh.uv -e
```

### Verify the installation

Close and reopen your Terminal / PowerShell window, then check that `uv` is available:

```bash
uv --version
```

If a version number (for example `uv 0.x.x`) prints out, you are ready for the next step.

---

## Step 2: Install project dependencies

Move into the project folder in your Terminal / PowerShell and run `uv sync`:

```bash
cd fm_analysis
uv sync
```

This creates a local virtual environment (`.venv`), downloads Python if needed, and installs all dependencies (`fmsave`, `streamlit`, `plotly`, `pandas`, etc.).

---

## Step 3: Run the application

Start the Streamlit dashboard with:

```bash
uv run streamlit run src/app.py
```

Your web browser will open automatically at **http://localhost:8501** (if it does not, open that URL manually).

- **First load:** Parsing a `.fm` save file takes roughly 20–30 seconds the first time you select a competition; subsequent league and chart switches are cached and fast.
- **Stopping the app:** Press `Ctrl + C` in the Terminal / PowerShell window.

---

## Using your own Football Manager save file

By default, the app loads the sample save file at `data/example_26_27.fm`.

To pass your own `.fm` save file path as an argument:

**macOS (OSX):**

```bash
uv run streamlit run src/app.py "$HOME/Library/Application Support/Sports Interactive/Football Manager 27/games/your_save.fm"
```

**Windows (PowerShell):**

```powershell
uv run streamlit run src/app.py "$env:USERPROFILE\Documents\Sports Interactive\Football Manager 27\games\your_save.fm"
```

*(Replace `your_save.fm` with your actual save filename.)*

---

## Troubleshooting

- **`uv: command not found` / `'uv' is not recognized`**: Close and reopen Terminal / PowerShell after installing `uv` so your `PATH` updates.
- **Port `8501` is already in use**: Run on a different port:
  ```bash
  uv run streamlit run src/app.py --server.port 8502
  ```
- **Need to update dependencies after pulling changes**: Re-run `uv sync`.

## Thanks

This application has built on the great work of [fmsave](https://github.com/rhiever/fmsave).

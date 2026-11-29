# Deploying the Dashboard

The dashboard can run on **Streamlit Community Cloud** for free, giving you a public link (for example `https://sp500-market-intelligence.streamlit.app`) to put on your CV, LinkedIn and README.

## Before you start

- The project must be on **GitHub** in a public repository, including the `data/` folder. The dashboard reads `data/cleaned/*.parquet` and the CSV files in `data/raw/`.
- Check it runs locally first:
  ```powershell
  streamlit run dashboard/app.py
  ```
  It opens at `http://localhost:8501`. Click through all five pages.

## Deploy

1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with your GitHub account.
2. Click **Create app** → **Deploy a public app from GitHub**.
3. Fill in:
   - **Repository**: your repository, e.g. `wasifehsan786/sp500-market-intelligence`
   - **Branch**: `main`
   - **Main file path**: `dashboard/app.py`
   - **App URL**: choose a short name, e.g. `sp500-market-intelligence`
4. Open **Advanced settings** → **Python version**: 3.13.
5. Click **Deploy**. The first build takes a few minutes.

Streamlit Cloud installs the packages in `dashboard/requirements.txt` (only what the dashboard needs, without Jupyter) and applies the theme in `.streamlit/config.toml`.

## After deploying

- Add the link to the top of `README.md`, for example as a badge:
  ```markdown
  [![Open the dashboard](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://sp500-market-intelligence.streamlit.app)
  ```
- Every push to `main` redeploys the app automatically.
- Apps on the free tier go to sleep after a period without visitors; the first visitor after that waits about a minute while it wakes up.

## If the deployment fails

Open **Manage app** (bottom right of the app) to see the logs.

| Error in the logs | Fix |
|---|---|
| `FileNotFoundError: ... data/cleaned/...parquet` | The data files are not on GitHub. Commit the `data/` folder (check it is not excluded by `.gitignore`) |
| `ModuleNotFoundError` | Add the missing package to `dashboard/requirements.txt` and push |
| `ModuleNotFoundError: No module named 'sp500'` | `src/sp500/` must be in the repository; the dashboard adds `src/` to the import path itself |

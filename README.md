# 📈 Global Markets Terminal

A free, public, multi-currency market analytics website built with **Python + Streamlit**.

- 🌍 **Market Pulse**: 8 world indices + 7 leading equities, scrolling live ticker tape, exchange open/closed clocks, Global Market Health gauge, return leaderboard, animated sparkline cards. **Click any card** to open its full analysis.
- 💱 **Any currency**: view everything in INR, USD, EUR, GBP, JPY or AED, converted with daily Yahoo Finance FX rates (with USD cross-rate fallback). Add any Yahoo ticker (e.g. `INFY.NS`, `MSFT`, `7203.T`).
- 🧮 **0–100 Performance Health Score**: trend (35) + momentum (35) + risk stability (30), with a full "How This Score Was Calculated" breakdown.
- 🛡️ **Bank-style risk metrics**: 1-day Value at Risk and expected shortfall (95%), beta vs the home index, Sortino ratio.
- 📄 **PDF research note**: download a one-page report for any index or stock from Asset Deep-Dive.
- ⚔️ **Compare Matrix**: 2–4 assets side by side, normalised return overlay, correlation heatmap, return spread.
- 👤 **Profile**: your own area with My Holdings, My Alerts and My Data (name, backup and restore).
- 💼 **My Holdings**: enter holdings, see live P&L, allocation by country and currency, a currency-risk stress test and portfolio VaR.
- ⭐ **Watchlist side panel & price alerts**: always visible on the left, pop-up alerts when a price crosses your level. 📺 **Multi-Chart** shows up to 6 watchlist charts on one screen. Portfolio and watchlist are saved only in the visitor's own browser.
- 🚀 **Fast**: only the tab you open is computed, and data is cached for 5 minutes.
- 📚 **Research**: company case studies (my hand-built Titan model, plus an automatic case study for any company from its Yahoo Finance annual statements) and the News Timeline.
- 📰 **News Timeline**: Google News headlines for any year or date range, filtered to 11 trusted financial publications and plotted on that period's price chart.
- 💎 **Titan Company case study (FY25–FY26)** with analyst commentary.
- ⚡ **Quick-Invest launcher**: Groww link and an optional Zerodha Kite basket button (you log in and confirm on Zerodha).

Cost: **₹0**. No paid APIs.

---

## 1. Project folder structure

```
global-markets-dashboard/
├── app.py                    ← the website (all tabs and UI)
├── requirements.txt          ← Python packages to install
├── README.md                 ← this guide
├── .gitignore                ← keeps secrets and junk out of GitHub
├── .streamlit/
│   ├── config.toml           ← dark theme colours
│   └── secrets.toml          ← your Zerodha key (NEVER uploaded to GitHub)
└── utils/
    ├── __init__.py
    ├── market_data.py        ← prices, FX conversion, stats, health score, risk metrics
    ├── news_fetcher.py       ← Google News RSS + trusted-source filter
    └── report.py             ← one-page PDF research note (fpdf2)
```

## 2. Code files

Every file listed above is complete and ready to run. Open each one in VS Code to read it; they are commented section by section.

---

## 3. Run it on your laptop (VS Code)

### Step 0: Install the tools (one time)
1. **Python 3.11 or newer**: download from https://www.python.org/downloads/.
   - **Windows:** on the first installer screen, tick **"Add python.exe to PATH"**, then click **Install Now**.
2. **VS Code**: https://code.visualstudio.com/. Open it, click the **Extensions** icon (four squares) on the left, search **Python**, click **Install** on the one by Microsoft.

### Step 1: Open the project
1. Download the `global-markets-dashboard` folder and unzip it somewhere easy, such as `Documents`.
2. In VS Code: **File → Open Folder…** → choose `global-markets-dashboard` → **Select Folder**. If asked "Do you trust the authors?", click **Yes, I trust the authors**.
3. Open a terminal: menu **Terminal → New Terminal**. It opens at the bottom, already inside the project folder.

### Step 2: Create a virtual environment and install packages

**Windows (PowerShell terminal):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```
If you get *"running scripts is disabled on this system"*, run this once, then repeat the `Activate.ps1` line:
```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

**Mac (zsh terminal):**
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

You'll know the environment is active when the terminal line starts with `(.venv)`.
If VS Code pops up "We noticed a new environment… select it?", click **Yes**.

### Step 3: Run the website
```bash
streamlit run app.py
```
Your browser opens **http://localhost:8501** with the dashboard. The first load takes 10–30 seconds while it downloads data for 15 assets; after that it's cached for 5 minutes.

To stop it: click in the terminal and press **Ctrl + C**.
Next time you only need: open folder → New Terminal → activate (`.venv\Scripts\Activate.ps1` or `source .venv/bin/activate`) → `streamlit run app.py`.

### Optional: enable the Zerodha Kite button
Open `.streamlit/secrets.toml` and replace the placeholder with your key from https://developers.kite.trade:
```toml
KITE_API_KEY = "your_real_key"
```
Without a key, the app simply hides the Kite button and keeps the Groww link.

---

## 4. Deploy it live for free (GitHub + Streamlit Community Cloud)

### Step 1: Create a GitHub account
1. Go to https://github.com/signup, enter email, password and username, verify the email.

### Step 2: Create a repository and upload the files
1. Click the **+** (top right) → **New repository**.
2. **Repository name:** `global-markets-dashboard`. Choose **Public**. Leave everything else unticked. Click **Create repository**.
3. On the new empty repo page, click the link **"uploading an existing file"**.
4. Open the project folder on your computer, select **`app.py`, `requirements.txt`, `README.md`, `.gitignore`, and the `utils` and `.streamlit` folders**, and drag them all into the GitHub page.
   - ⚠️ Do **not** upload the `.venv` folder.
   - ⚠️ Before dragging, **delete `secrets.toml` from your `.streamlit` folder copy** (or drag only `config.toml` from inside it), so your key never goes public.
   - Mac tip: files starting with a dot are hidden in Finder. Press **Cmd + Shift + .** to show them.
5. Scroll down and click **Commit changes**.
6. Check the repo shows `app.py`, `requirements.txt`, `utils/` and `.streamlit/config.toml`.

*(Prefer the terminal? From the project folder:)*
```bash
git init
git add .
git commit -m "Global Markets Terminal"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/global-markets-dashboard.git
git push -u origin main
```
`.gitignore` already keeps `.venv` and `secrets.toml` out.

### Step 3: Deploy on Streamlit Community Cloud
1. Go to https://share.streamlit.io and click **Continue with GitHub**. Authorise Streamlit.
2. Click **Create app** (top right) → choose **"Deploy a public app from GitHub"**.
3. Fill in:
   - **Repository:** `YOUR-USERNAME/global-markets-dashboard`
   - **Branch:** `main`
   - **Main file path:** `app.py`
   - **App URL:** type a memorable name, e.g. `global-markets-terminal` → your link becomes `https://global-markets-terminal.streamlit.app`
4. *(Optional, for the Zerodha button)* Click **Advanced settings** → in **Secrets** paste:
   ```toml
   KITE_API_KEY = "your_real_key"
   ```
   → **Save**.
5. Click **Deploy**. Wait 2–4 minutes while it installs packages. The site then opens automatically.
6. Copy the `https://….streamlit.app` link from your browser's address bar. That's the link to send to your HSBC contact.

### Updating the site later
Edit a file on GitHub (pencil icon → **Commit changes**) or `git push` again; Streamlit Cloud redeploys automatically within a minute.

### Troubleshooting
| Problem | Fix |
|---|---|
| `ModuleNotFoundError` on Cloud | Make sure `requirements.txt` is in the repo's top folder. |
| "Market data temporarily unavailable" | Yahoo occasionally rate-limits shared cloud servers. Wait a minute and press **Refresh data now**. |
| No news headlines | Google News RSS may be rate-limiting; try again later or widen the date range. |
| App "went to sleep" | Free apps sleep after a few days with no visitors. Anyone opening the link can click **"Yes, get this app back up"**; it wakes in ~30 seconds. Open it yourself shortly before your HSBC meeting. |

---

⚖️ *Educational market-analytics and personal portfolio project. Not SEBI-registered investment advice, research or a brokerage. Investments in securities are subject to market risks.*

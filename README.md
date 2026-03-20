# Should I Be Trading?

A real-time market conditions dashboard that analyzes volatility, momentum, trend, breadth, and macro indicators to give you a simple YES / CAUTION / NO answer on whether current conditions favor active trading. It fetches live data from Yahoo Finance, FRED, and Finnhub, scores five categories, and presents everything in a Bloomberg-terminal-style dark interface.

## Prerequisites

1. **Docker Desktop** -- Download and install from [https://www.docker.com/products/docker-desktop/](https://www.docker.com/products/docker-desktop/). After installing, open Docker Desktop and wait until the whale icon in the system tray shows "Docker Desktop is running."

2. **API Keys**
   - **FRED** (required) -- Free key from the Federal Reserve Bank of St. Louis. Register at [https://fred.stlouisfed.org/docs/api/api_key.html](https://fred.stlouisfed.org/docs/api/api_key.html). Used for treasury yield data.
   - **Finnhub** (optional) -- Free key from [https://finnhub.io/register](https://finnhub.io/register). Used for the economic calendar (FOMC, CPI, NFP dates). If you skip this, the dashboard falls back to hardcoded FOMC dates and still works fine.

## Quick Start

1. **Copy the example config.** In the project folder, find the file `.env.example`. Make a copy of it and rename the copy to `.env` (just `.env`, no other name).

2. **Add your API keys.** Open the `.env` file in Notepad. Replace `your_fred_api_key_here` with your actual FRED key. If you have a Finnhub key, replace that placeholder too. Save and close.

3. **Run the dashboard.** Double-click `start.bat`. It will build the app (this takes a couple of minutes the first time), then open your browser to [http://localhost:3000](http://localhost:3000).

## What the Dashboard Shows

- **Decision (YES / CAUTION / NO)** -- The top-level recommendation based on all indicators combined.
- **Market Quality Score** -- Weighted average of five category scores: Volatility (25%), Momentum (25%), Trend (20%), Breadth (20%), and Macro (10%).
- **Execution Window Score** -- Measures whether breakouts are following through, gains are holding, pullbacks are being bought, and whether there has been a recent high-volume follow-through day.
- **Sector Heatmap** -- An at-a-glance view of all 11 S&P 500 sectors showing daily change, RSI, and moving average status.
- **Alert Banner** -- Warns you when FOMC, CPI, or NFP events are within 7 days.
- **Swing / Day Toggle** -- Switch between parameters tuned for multi-day swing trades vs. intraday setups.

The dashboard auto-refreshes every 45 seconds. The backend caches data for 30 seconds to avoid hitting rate limits.

## Troubleshooting

**Docker Desktop says "WSL 2 installation is incomplete"**
Open PowerShell as Administrator and run: `wsl --install`. Restart your computer, then open Docker Desktop again.

**Docker Desktop shows "Docker Engine stopped"**
Click the "Start" button inside Docker Desktop. If that does not work, right-click the Docker whale icon in the system tray and select "Restart Docker Desktop." Wait a minute for it to fully start.

**The browser opens but shows a blank page or "connection refused"**
The containers may still be starting. Wait 30 seconds and refresh the page. If it still does not work, open a terminal in the project folder and run `docker-compose logs` to check for errors.

**"Error: .env file not found!"**
You need to create the `.env` file. See step 1 of Quick Start above.

**The dashboard loads but shows "Connection Error"**
The backend may still be fetching data for the first time. Wait 15 seconds and click the Retry button. If the problem persists, check that your FRED API key is valid by visiting `https://api.stlouisfed.org/fred/series?series_id=DGS10&api_key=YOUR_KEY&file_type=json` in your browser.

**"port 3000 is already in use"**
Another application is using port 3000. Either close that application, or edit `docker-compose.yml` and change `"3000:80"` to a different port like `"3001:80"`, then access the dashboard at `http://localhost:3001`.

**How do I stop the dashboard?**
Press any key in the terminal window where `start.bat` is running. Or open a terminal in the project folder and run `docker-compose down`.

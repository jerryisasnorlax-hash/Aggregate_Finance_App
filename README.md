Market Desk - phone and iPad app

This folder is a complete web app. Put it on any free static host, open the link
in Safari, then Share > Add to Home Screen. It opens full screen with its own icon.

Easiest host: GitHub Pages
1. Create a free GitHub account, then a new repository (e.g. "market-desk").
2. Upload every file in this folder (index.html, manifest.webmanifest, the three PNGs).
3. Settings > Pages > Source: "Deploy from a branch", branch "main", folder "/ (root)".
4. After a minute your app is at https://YOUR-NAME.github.io/market-desk/

Privacy: the app starts empty. Holdings and API keys are stored only in the
browser on each device - never in these files - so the public link shows nothing personal.

Moving your holdings: in the Claude version tap "Copy backup", then in the
phone app tap "Paste a list", paste, and tap "Add positions".

Live data: tap "Live feeds" and enter a free Finnhub key (finnhub.io) for real
quotes, trade-by-trade ticks and news. Optional Alpha Vantage key for real daily history.
The AI agent tab only works inside the Claude app.

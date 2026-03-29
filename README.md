# Shared Success Discovery Station
Micro-Influencer Lead Generation Platform powered by Apify Instagram Scrapers.

## Running Locally

1. Open the project folder in VS Code
2. Open the terminal (`Ctrl + ~`)
3. Run:
```
python -m streamlit run streamlit_app.py
```
4. Open your browser to `http://localhost:8501`

> Note: Do not use `launch.bat` — use the command above instead.

## Requirements

- Python 3.x
- Apify API token ([get one at apify.com](https://apify.com))

Install dependencies (first time only):
```
pip install -r requirements.txt
pip install streamlit matplotlib
```

## How It Works

1. **Phase 1 — Hashtag Discovery**: Searches Instagram hashtags to find accounts in your niche
2. **Phase 2 — Deep Profile Audit**: Pulls the last 15 posts, engagement data, and contact info for qualified profiles
3. **Phase 3 — Analytics**: Calculates engagement rate, posting frequency, and revenue potential

## Tips for Better Results

- Use niche hashtags (e.g. `wellnesscoach`, `holistichealth`) instead of broad ones (e.g. `wellness`)
- Enter multiple hashtags, one per line
- Set Max Profiles to Deep-Audit to 100 for more leads

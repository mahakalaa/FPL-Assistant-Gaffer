# ⚽ FPL Assistant Gaffer: An AI-Orchestrated Decision Engine

A multi-agent Python system designed to optimize Fantasy Premier League transfers by merging quantitative performance metrics with qualitative real-time injury news.

## 🚀 The Product Vision
As a Product Manager, I built this tool to solve "Information Overload" in FPL. The system acts as a **Decision Support Layer**, filtering 800+ players into a high-signal "Top Prospects" list and cross-referencing them with automated web-scraped injury reports.

## 🛠️ The Technical Stack
* **Engine:** Python 3.12
* **Data Ingestion:** Official FPL API (`bootstrap-static`)
* **Web Intelligence:** Firecrawl (for automated injury scraping & Entity Extraction)
* **Logic Layer:** Persistent AI instructions (`.cursorrules`) implementing a "Logic of Luck" framework.
* **Automation:** GitHub Actions (scheduled weekly reports)

## 🧠 Key Features & Logic
### 1. The Quant Filter
Reduces the search space by 95% by filtering for:
* `chance_of_playing_next_round == 100`
* `ep_next > 4.0` (Expected Points)
* `form > 5.0`

### 2. The Scout (Firecrawl Agent)
Autonomously scrapes `premierinjuries.com` using **Fuzzy String Matching** to identify red flags that the official API might lag on (e.g., mid-week hamstring tears).

### 3. The Assistant Gaffer (Orchestrator)
A reasoning layer that resolves data conflicts. If a player has elite stats but a "Scout" flag, the Gaffer automatically disqualifies the asset and pivots to the next-best healthy alternative.

## 📊 Sample Output (The Gaffer's Dashboard)
| Rank | Player | Cost | Form | EP Next | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | O'Riley | £5.1m | 9.0 | 9.5 | ✅ READY |
| 2 | Semenyo | £8.3m | 8.2 | 8.7 | ✅ READY |
| 3 | Rodrigo | £6.3m | 5.2 | 5.7 | ❌ DANGER (Hamstring) |

## 📈 Future Roadmap
* **Market Sentiment Analysis:** Scrape Reddit/Twitter for "Differential" pick trends.
* **Understat Integration:** Compare FPL Expected Points (EP) against xG/xA for "Hidden Gem" detection.
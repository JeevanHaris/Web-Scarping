# PriceTrack — Smart Price History Tracker
### A Buyhatke-style price tracker built with FastAPI + HTML/CSS/JS

---

## 🚀 Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Start the backend
```bash
cd backend
uvicorn main:app --reload --port 8000
```

### 3. Open the frontend
Open `frontend/index.html` in your browser  
*(Or visit http://localhost:8000 — the API also serves the HTML)*

---

## 🌟 Features

| Feature | Description |
|---|---|
| 🔍 **URL Tracking** | Paste any Amazon/Flipkart product URL |
| 📊 **Price History Graph** | 30/90/180-day interactive chart (Chart.js) |
| 🧠 **Buy Score** | 0–100 intelligent buy rating based on price percentile |
| 🔥 **Verdict System** | EXCELLENT / GOOD / AVERAGE / HIGH / OVERPRICED |
| 📉 **Stats Dashboard** | All-time low/high, 30-day avg, savings vs peak |
| 💾 **Persistent DB** | Products saved to `price_db.json` |
| 🔴 **Sale Detection** | Red diamond markers on chart for sale events |
| 🗑 **Remove Products** | Clean up your watchlist |
| ✨ **Demo Mode** | Preloaded with 5 real-world products |

---

## 🏗 Project Structure

```
pricetracker/
├── backend/
│   └── main.py          # FastAPI app
├── frontend/
│   └── index.html       # Single-file frontend (HTML+CSS+JS+Chart.js)
├── requirements.txt
└── README.md
```

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/track` | Track a new product URL |
| GET | `/api/products` | List all tracked products |
| GET | `/api/product/{id}` | Get single product with analysis |
| DELETE | `/api/product/{id}` | Remove a product |
| POST | `/api/update-price` | Log a new price point |
| GET | `/api/demo-products` | Seed 5 demo products |

---

## 🧩 How the Buy Score Works

The score (0–100) is based on the **price percentile** within 180-day history:

| Score | Rating | Percentile | What it means |
|---|---|---|---|
| 90–100 | 🔥 EXCELLENT | 0–15% | Near all-time low |
| 70–89 | ✅ GOOD | 15–35% | Below average price |
| 45–69 | ⚖️ AVERAGE | 35–55% | Around average |
| 25–44 | ⚠️ HIGH | 55–75% | Above average |
| 0–24 | ❌ OVERPRICED | 75–100% | Near all-time high |

---

## 🔧 Tech Stack

- **Backend**: Python · FastAPI · BeautifulSoup4 · Uvicorn
- **Frontend**: HTML5 · CSS3 · Vanilla JavaScript · Chart.js 4
- **Storage**: JSON file database (`price_db.json`)
- **Fonts**: Syne (headings) · DM Sans (body)

---

## 📌 Notes

> Real-time scraping from Amazon/Flipkart may be blocked by anti-bot measures.
> For production use, consider integrating a proxy or a price data API like
> RapidAPI's Amazon Price Tracker or Keepa API.
> The price history in this demo is **realistically simulated** when scraping fails.

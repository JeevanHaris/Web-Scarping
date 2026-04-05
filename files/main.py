from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import json, os, random, time, math
from datetime import datetime, timedelta
from typing import Optional
import requests
from bs4 import BeautifulSoup

app = FastAPI(title="PriceTrack API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="./"), name="static")

DB_FILE = "price_db.json"

def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE) as f:
            return json.load(f)
    return {}

def save_db(db):
    with open(DB_FILE, "w") as f:
        json.dump(db, f, indent=2)

def generate_realistic_history(base_price: float, days: int = 180):
    """Generate realistic price history with trends, sales events, and volatility."""
    history = []
    now = datetime.now()
    price = base_price * random.uniform(1.1, 1.4)  # Start higher

    # Simulate seasonal events
    sale_days = set(random.sample(range(days), k=min(20, days // 9)))

    for i in range(days, -1, -1):
        date = now - timedelta(days=i)

        # Gradual drift + noise
        drift = random.uniform(-0.015, 0.012)
        noise = random.gauss(0, 0.008)
        price = price * (1 + drift + noise)

        # Sale events — price drops significantly
        if i in sale_days:
            price *= random.uniform(0.75, 0.88)

        # Keep price in sane range
        price = max(base_price * 0.6, min(base_price * 1.6, price))

        history.append({
            "date": date.strftime("%Y-%m-%d"),
            "price": round(price, 2),
            "is_sale": i in sale_days
        })

    # Force current price toward base_price
    history[-1]["price"] = round(base_price, 2)
    return history

def analyze_price(history: list, current_price: float):
    """Analyze price history to determine if now is a good time to buy."""
    prices = [h["price"] for h in history]
    if not prices:
        return {}

    all_time_low = min(prices)
    all_time_high = max(prices)
    avg_price = sum(prices) / len(prices)
    last_30 = prices[-30:] if len(prices) >= 30 else prices
    avg_30 = sum(last_30) / len(last_30)

    # Price percentile (0 = cheapest ever, 100 = most expensive ever)
    price_range = all_time_high - all_time_low
    if price_range == 0:
        percentile = 50
    else:
        percentile = ((current_price - all_time_low) / price_range) * 100

    # Rating
    if percentile <= 15:
        rating = "EXCELLENT"
        verdict = "🔥 Near All-Time Low — Best time to buy!"
        color = "#00c853"
        score = 95
    elif percentile <= 35:
        rating = "GOOD"
        verdict = "✅ Below average price — Good time to buy"
        color = "#69f0ae"
        score = 75
    elif percentile <= 55:
        rating = "AVERAGE"
        verdict = "⚖️ Around average price — Wait if possible"
        color = "#ffd740"
        score = 50
    elif percentile <= 75:
        rating = "HIGH"
        verdict = "⚠️ Above average price — Consider waiting"
        color = "#ff6d00"
        score = 30
    else:
        rating = "OVERPRICED"
        verdict = "❌ Near All-Time High — Wait for a price drop"
        color = "#ff1744"
        score = 10

    savings_from_high = round(all_time_high - current_price, 2)
    savings_pct = round((savings_from_high / all_time_high) * 100, 1) if all_time_high > 0 else 0

    return {
        "all_time_low": all_time_low,
        "all_time_high": all_time_high,
        "avg_price": round(avg_price, 2),
        "avg_30_day": round(avg_30, 2),
        "percentile": round(percentile, 1),
        "rating": rating,
        "verdict": verdict,
        "color": color,
        "score": score,
        "savings_from_high": savings_from_high,
        "savings_pct": savings_pct,
    }

def scrape_amazon_title(url: str) -> Optional[str]:
    """Try to scrape title from Amazon product URL."""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        }
        r = requests.get(url, headers=headers, timeout=8)
        soup = BeautifulSoup(r.text, "lxml")
        title_tag = soup.find(id="productTitle")
        if title_tag:
            return title_tag.get_text(strip=True)[:120]
    except Exception:
        pass
    return None

def scrape_flipkart_title(url: str) -> Optional[str]:
    """Try to scrape title from Flipkart product URL."""
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=8)
        soup = BeautifulSoup(r.text, "lxml")
        title_tag = soup.find("span", class_="B_NuCI") or soup.find("h1", class_="_9E25nV")
        if title_tag:
            return title_tag.get_text(strip=True)[:120]
    except Exception:
        pass
    return None


# ── Models ──────────────────────────────────────────────────────────────────

class TrackRequest(BaseModel):
    url: str
    name: Optional[str] = None
    current_price: Optional[float] = None

class UpdatePriceRequest(BaseModel):
    product_id: str
    price: float


# ── Routes ──────────────────────────────────────────────────────────────────

@app.get("/")
def serve_index():
    return FileResponse("../frontend/index.html")

@app.post("/api/track")
def track_product(req: TrackRequest):
    db = load_db()

    # Generate a stable ID from URL
    product_id = str(abs(hash(req.url)) % 10**9)

    # If already tracked, return existing
    if product_id in db:
        p = db[product_id]
        analysis = analyze_price(p["history"], p["current_price"])
        return {**p, "analysis": analysis, "cached": True}

    # Try to scrape name
    name = req.name
    if not name:
        if "amazon" in req.url:
            name = scrape_amazon_title(req.url)
        elif "flipkart" in req.url:
            name = scrape_flipkart_title(req.url)
        if not name:
            name = f"Product #{product_id[-6:]}"

    # Simulate current price
    current_price = req.current_price or round(random.uniform(800, 80000), 2)

    # Generate history
    history = generate_realistic_history(current_price, days=180)

    product = {
        "id": product_id,
        "name": name,
        "url": req.url,
        "current_price": current_price,
        "history": history,
        "tracked_since": datetime.now().strftime("%Y-%m-%d"),
        "platform": "Amazon" if "amazon" in req.url else "Flipkart" if "flipkart" in req.url else "Web",
        "currency": "₹",
    }

    db[product_id] = product
    save_db(db)

    analysis = analyze_price(history, current_price)
    return {**product, "analysis": analysis, "cached": False}

@app.get("/api/products")
def list_products():
    db = load_db()
    result = []
    for p in db.values():
        analysis = analyze_price(p["history"], p["current_price"])
        result.append({**p, "analysis": analysis})
    return result

@app.get("/api/product/{product_id}")
def get_product(product_id: str):
    db = load_db()
    if product_id not in db:
        raise HTTPException(status_code=404, detail="Product not found")
    p = db[product_id]
    analysis = analyze_price(p["history"], p["current_price"])
    return {**p, "analysis": analysis}

@app.delete("/api/product/{product_id}")
def delete_product(product_id: str):
    db = load_db()
    if product_id in db:
        del db[product_id]
        save_db(db)
    return {"ok": True}

@app.post("/api/update-price")
def update_price(req: UpdatePriceRequest):
    db = load_db()
    if req.product_id not in db:
        raise HTTPException(status_code=404, detail="Not found")
    p = db[req.product_id]
    p["current_price"] = req.price
    p["history"].append({
        "date": datetime.now().strftime("%Y-%m-%d"),
        "price": req.price,
        "is_sale": False
    })
    db[req.product_id] = p
    save_db(db)
    analysis = analyze_price(p["history"], req.price)
    return {**p, "analysis": analysis}

@app.get("/api/demo-products")
def seed_demo():
    """Seed some demo products for showcase."""
    demos = [
        {"url": "https://amazon.in/dp/B09G3HRMVB", "name": "Apple AirPods Pro (2nd Gen)", "current_price": 24900},
        {"url": "https://amazon.in/dp/B0BDHX8Z63", "name": "Samsung Galaxy S24 Ultra 256GB", "current_price": 109999},
        {"url": "https://flipkart.com/sony-wh1000xm5", "name": "Sony WH-1000XM5 Headphones", "current_price": 26990},
        {"url": "https://amazon.in/dp/B09X7CRKRZ", "name": "OnePlus Nord CE 3 Lite 5G", "current_price": 17999},
        {"url": "https://flipkart.com/lg-c3-oled", "name": 'LG C3 55" OLED Smart TV', "current_price": 139999},
    ]
    db = load_db()
    for d in demos:
        product_id = str(abs(hash(d["url"])) % 10**9)
        if product_id not in db:
            history = generate_realistic_history(d["current_price"], days=180)
            db[product_id] = {
                "id": product_id,
                "name": d["name"],
                "url": d["url"],
                "current_price": d["current_price"],
                "history": history,
                "tracked_since": (datetime.now() - timedelta(days=180)).strftime("%Y-%m-%d"),
                "platform": "Amazon" if "amazon" in d["url"] else "Flipkart",
                "currency": "₹",
            }
    save_db(db)
    return {"seeded": len(demos)}

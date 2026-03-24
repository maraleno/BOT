"""
BetBot AI - Python Backend
Scraping: nadcházející zápasy, výsledky, zranění, kurzy
Nasazení: Railway.app
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import requests
from bs4 import BeautifulSoup
import os
import re
from datetime import datetime, timedelta

app = Flask(__name__)
CORS(app)  # Povolí requesty z prohlížeče

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (Chrome/120.0.0.0 Safari/537.36)",
    "Accept-Language": "cs-CZ,cs;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# ─────────────────────────────────────────────
# POMOCNÉ FUNKCE
# ─────────────────────────────────────────────

def safe_get(url, timeout=10):
    """Bezpečný HTTP GET s error handlingem."""
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout)
        r.raise_for_status()
        return r
    except Exception as e:
        print(f"[SCRAPE ERROR] {url}: {e}")
        return None


def parse_soup(url):
    r = safe_get(url)
    if not r:
        return None
    return BeautifulSoup(r.text, "html.parser")


# ─────────────────────────────────────────────
# SCRAPER 1: NADCHÁZEJÍCÍ ZÁPASY — Livesport
# ─────────────────────────────────────────────

LEAGUE_LIVESPORT = {
    "Premier League":    "https://www.livesport.cz/fotbal/anglie/premier-league/program/",
    "Bundesliga":        "https://www.livesport.cz/fotbal/nemecko/bundesliga/program/",
    "La Liga":           "https://www.livesport.cz/fotbal/spanelsko/primera-division/program/",
    "Serie A":           "https://www.livesport.cz/fotbal/italie/serie-a/program/",
    "Ligue 1":           "https://www.livesport.cz/fotbal/francie/ligue-1/program/",
    "Champions League":  "https://www.livesport.cz/fotbal/evropa/liga-mistru/program/",
    "Europa League":     "https://www.livesport.cz/fotbal/evropa/liga-evropy/program/",
    "Czech First League":"https://www.livesport.cz/fotbal/cesko/fortuna-liga/program/",
    "NHL":               "https://www.livesport.cz/hokej/usa/nhl/program/",
    "NBA":               "https://www.livesport.cz/basketbal/usa/nba/program/",
}

def scrape_fixtures(league):
    """Scrape nadcházejících zápasů z Livesport."""
    url = LEAGUE_LIVESPORT.get(league)
    if not url:
        return []

    soup = parse_soup(url)
    if not soup:
        return []

    fixtures = []
    # Livesport používá data-* atributy nebo specifické CSS třídy
    # Hledáme zápasy v tabulce
    rows = soup.select("[class*='event__match'], [class*='sportName'], tr[id*='g_1']")

    for row in rows[:15]:
        try:
            home = row.select_one("[class*='event__homeParticipant'], [class*='home']")
            away = row.select_one("[class*='event__awayParticipant'], [class*='away']")
            time = row.select_one("[class*='event__time'], [class*='time']")

            if home and away:
                fixtures.append({
                    "home": home.get_text(strip=True),
                    "away": away.get_text(strip=True),
                    "time": time.get_text(strip=True) if time else "TBD",
                })
        except Exception:
            continue

    return fixtures


# ─────────────────────────────────────────────
# SCRAPER 2: VÝSLEDKY — BBC Sport
# ─────────────────────────────────────────────

LEAGUE_BBC = {
    "Premier League":   "https://www.bbc.com/sport/football/premier-league/results",
    "Champions League": "https://www.bbc.com/sport/football/european/champions-league/results",
    "Bundesliga":       "https://www.bbc.com/sport/football/german-bundesliga/results",
    "La Liga":          "https://www.bbc.com/sport/football/spanish-la-liga/results",
    "Serie A":          "https://www.bbc.com/sport/football/italian-serie-a/results",
}

def scrape_results(league):
    """Scrape posledních výsledků z BBC Sport."""
    url = LEAGUE_BBC.get(league)
    if not url:
        # Záloha — zkus Livesport výsledky
        base = LEAGUE_LIVESPORT.get(league, "").replace("/program/", "/vysledky/")
        url = base if base else None

    if not url:
        return []

    soup = parse_soup(url)
    if not soup:
        return []

    results = []
    # BBC Sport struktura
    matches = soup.select("li[class*='sp-c-fixture'], article[class*='sp-c-fixture']")
    for m in matches[:10]:
        try:
            teams = m.select("[class*='sp-c-fixture__team-name-trunc'], [class*='team']")
            scores = m.select("[class*='sp-c-fixture__number'], [class*='score']")
            if len(teams) >= 2:
                results.append({
                    "home":       teams[0].get_text(strip=True),
                    "away":       teams[1].get_text(strip=True),
                    "score_home": scores[0].get_text(strip=True) if scores else "?",
                    "score_away": scores[1].get_text(strip=True) if len(scores) > 1 else "?",
                })
        except Exception:
            continue

    return results


# ─────────────────────────────────────────────
# SCRAPER 3: ZRANĚNÍ — BBC Sport / Transfermarkt
# ─────────────────────────────────────────────

LEAGUE_INJURIES = {
    "Premier League":   "https://www.bbc.com/sport/football/premier-league/injuries-and-suspensions",
    "Champions League": "https://www.bbc.com/sport/football/european/champions-league/injuries-and-suspensions",
    "Bundesliga":       "https://www.bbc.com/sport/football/german-bundesliga/injuries-and-suspensions",
    "La Liga":          "https://www.bbc.com/sport/football/spanish-la-liga/injuries-and-suspensions",
    "Serie A":          "https://www.bbc.com/sport/football/italian-serie-a/injuries-and-suspensions",
}

def scrape_injuries(league):
    """Scrape zranění z BBC Sport."""
    url = LEAGUE_INJURIES.get(league)
    if not url:
        return []

    soup = parse_soup(url)
    if not soup:
        return []

    injuries = []
    # Hledáme tabulku zranění
    rows = soup.select("tr[class*='injury'], [class*='injury-list'] li, table tr")
    for row in rows[:20]:
        try:
            cells = row.select("td, th")
            if len(cells) >= 2:
                player = cells[0].get_text(strip=True)
                team   = cells[1].get_text(strip=True) if len(cells) > 1 else ""
                reason = cells[2].get_text(strip=True) if len(cells) > 2 else "Zranění"
                status = cells[3].get_text(strip=True) if len(cells) > 3 else ""
                if player and len(player) > 2:
                    injuries.append({
                        "player": player,
                        "team":   team,
                        "reason": reason,
                        "status": status,
                    })
        except Exception:
            continue

    return injuries


# ─────────────────────────────────────────────
# SCRAPER 4: KURZY — Tipsport / Betano
# ─────────────────────────────────────────────

def scrape_odds_tipsport(league):
    """Scrape kurzů z Tipsport."""
    league_slugs = {
        "Premier League":    "fotbal/anglie/premier-league",
        "Czech First League":"fotbal/ceska-republika/fortuna-liga",
        "Bundesliga":        "fotbal/nemecko/bundesliga",
        "La Liga":           "fotbal/spanelsko/la-liga",
        "Champions League":  "fotbal/evropa/liga-mistru",
    }
    slug = league_slugs.get(league)
    if not slug:
        return []

    url = f"https://www.tipsport.cz/kurzy/{slug}"
    soup = parse_soup(url)
    if not soup:
        return []

    odds_list = []
    # Tipsport specifická struktura
    matches = soup.select("[class*='offer-row'], [data-event-id]")
    for m in matches[:10]:
        try:
            home = m.select_one("[class*='home-competitor'], [class*='event-name']")
            away = m.select_one("[class*='away-competitor']")
            odds = m.select("[class*='odd-value'], [class*='o-bet-button__odd']")
            if home:
                odds_list.append({
                    "home":     home.get_text(strip=True),
                    "away":     away.get_text(strip=True) if away else "",
                    "odds_1":   odds[0].get_text(strip=True) if len(odds) > 0 else "?",
                    "odds_x":   odds[1].get_text(strip=True) if len(odds) > 1 else "?",
                    "odds_2":   odds[2].get_text(strip=True) if len(odds) > 2 else "?",
                })
        except Exception:
            continue

    return odds_list


# ─────────────────────────────────────────────
# API ENDPOINTY
# ─────────────────────────────────────────────

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "time": datetime.now().isoformat()})


@app.route("/api/data", methods=["GET"])
def get_all_data():
    """Hlavní endpoint — vrátí všechna data pro danou ligu."""
    league = request.args.get("league", "Premier League")

    print(f"[REQUEST] Scraping data for: {league}")

    # Spusť všechny scrapery paralelně
    from concurrent.futures import ThreadPoolExecutor, as_completed

    results = {
        "league":   league,
        "fixtures": [],
        "results":  [],
        "injuries": [],
        "odds":     [],
        "errors":   [],
        "scraped_at": datetime.now().isoformat(),
    }

    tasks = {
        "fixtures": (scrape_fixtures, league),
        "results":  (scrape_results,  league),
        "injuries": (scrape_injuries, league),
        "odds":     (scrape_odds_tipsport, league),
    }

    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = {executor.submit(fn, arg): key for key, (fn, arg) in tasks.items()}
        for future in as_completed(futures):
            key = futures[future]
            try:
                results[key] = future.result()
                print(f"  ✅ {key}: {len(results[key])} items")
            except Exception as e:
                results["errors"].append(f"{key}: {str(e)}")
                print(f"  ❌ {key}: {e}")

    return jsonify(results)


@app.route("/api/fixtures", methods=["GET"])
def get_fixtures():
    league = request.args.get("league", "Premier League")
    return jsonify({"fixtures": scrape_fixtures(league), "league": league})


@app.route("/api/results", methods=["GET"])
def get_results():
    league = request.args.get("league", "Premier League")
    return jsonify({"results": scrape_results(league), "league": league})


@app.route("/api/injuries", methods=["GET"])
def get_injuries():
    league = request.args.get("league", "Premier League")
    return jsonify({"injuries": scrape_injuries(league), "league": league})


@app.route("/api/odds", methods=["GET"])
def get_odds():
    league = request.args.get("league", "Premier League")
    return jsonify({"odds": scrape_odds_tipsport(league), "league": league})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)

# BetBot AI — Python Backend

Scraping backend pro BetBot AI. Sbírá reálná data o zápasech, výsledcích, zraněních a kurzech.

## Co scrape

| Zdroj | Data |
|-------|------|
| Livesport.cz | Nadcházející zápasy |
| BBC Sport | Výsledky posledních zápasů |
| BBC Sport | Zranění a absence hráčů |
| Tipsport.cz | Kurzy 1X2 |

## Endpointy

```
GET /health                          — test jestli backend běží
GET /api/data?league=Premier League  — všechna data najednou
GET /api/fixtures?league=Bundesliga  — jen zápasy
GET /api/results?league=La Liga      — jen výsledky
GET /api/injuries?league=Serie A     — jen zranění
GET /api/odds?league=Champions League — jen kurzy
```

## Deploy na Railway.app (ZDARMA)

### 1. Nahraj kód na GitHub

```bash
git init
git add .
git commit -m "BetBot backend"
git branch -M main
git remote add origin https://github.com/TVUJ-USERNAME/betbot-backend.git
git push -u origin main
```

### 2. Deploy na Railway

1. Jdi na **railway.app** → přihlaš se přes GitHub
2. Klikni **"New Project"** → **"Deploy from GitHub repo"**
3. Vyber repozitář `betbot-backend`
4. Railway automaticky detekuje Python a nasadí aplikaci
5. Po deployi klikni na projekt → **"Settings"** → **"Generate Domain"**
6. Dostaneš URL ve tvaru: `https://betbot-backend-xxx.railway.app`

### 3. Nastav URL do BetBot HTML

V souboru `betting-analyzer.html` najdi:
```javascript
const BACKEND_URL = 'https://TVUJ-BACKEND.railway.app';
```
A nahraď za svoji Railway URL.

## Lokální spuštění

```bash
pip install -r requirements.txt
python app.py
```

Backend poběží na `http://localhost:5000`

## Podporované ligy

- Premier League
- Bundesliga  
- La Liga
- Serie A
- Ligue 1
- Champions League
- Europa League
- Czech First League
- NHL
- NBA

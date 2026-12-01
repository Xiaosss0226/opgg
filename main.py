import os
import requests
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

RIOT_API_KEY = os.getenv("RIOT_API_KEY", "")

# 對應各伺服器的官方區域路由
PLATFORM_MAP = {
    "TW": ("asia", "tw2"),
    "OCE": ("sea", "oc1"),
    "KR": ("asia", "kr"),
    "JP": ("asia", "jp1"),
    "NA": ("americas", "na1"),
}

@app.get("/")
def home():
    return {"status": "Riot 官方 API 串接運作中"}

@app.get("/api/search")
def search_player(summoner: str, region: str = "OCE"):
    if not RIOT_API_KEY:
        raise HTTPException(status_code=500, detail="伺服器尚未設定 RIOT_API_KEY")

    if "#" not in summoner:
        raise HTTPException(status_code=400, detail="請務必輸入包含 # 的完整 Riot ID（例如：名稱#OCE）")

    game_name, tag_line = summoner.strip().split("#", 1)
    regional_route, platform_route = PLATFORM_MAP.get(region.upper(), ("sea", "oc1"))
    headers = {"X-Riot-Token": RIOT_API_KEY}

    # 1. 透過 Riot ID (名稱 + 標籤) 查詢帳號 PUUID
    account_url = f"https://{regional_route}.api.riotgames.com/riot/account/v1/accounts/by-riot-id/{game_name}/{tag_line}"
    acc_res = requests.get(account_url, headers=headers)

    if acc_res.status_code == 403:
        raise HTTPException(status_code=403, detail="Riot API Key 已過期（每24小時需至官網重新生成一次）")
    if acc_res.status_code == 404:
        raise HTTPException(status_code=404, detail=f"Riot 官方資料庫找不到 {game_name}#{tag_line}，請確認大小寫或標籤")
    if not acc_res.ok:
        raise HTTPException(status_code=acc_res.status_code, detail=acc_res.text)

    puuid = acc_res.json()["puuid"]

    # 2. 用 PUUID 查詢等級與召喚師資料
    summoner_url = f"https://{platform_route}.api.riotgames.com/lol/summoner/v4/summoners/by-puuid/{puuid}"
    sum_res = requests.get(summoner_url, headers=headers)
    sum_data = sum_res.json() if sum_res.ok else {}

    # 3. 查詢牌位資訊（單雙排）
    league_url = f"https://{platform_route}.api.riotgames.com/lol/league/v4/entries/by-puuid/{puuid}"
    league_res = requests.get(league_url, headers=headers)
    tier_str = "無牌位"
    if league_res.ok:
        for entry in league_res.json():
            if entry.get("queueType") == "RANKED_SOLO_5x5":
                tier_str = f"{entry.get('tier')} {entry.get('rank')} ({entry.get('leaguePoints')} LP) - {entry.get('wins')}勝 {entry.get('losses')}敗"
                break

    return {
        "name": f"{game_name}#{tag_line}",
        "level": sum_data.get("summonerLevel", "N/A"),
        "tier_info": tier_str
    }

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from opgg.opgg import OPGG
from opgg.params import Region

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {"status": "OP.GG API 運作中"}

@app.get("/api/search")
def search_player(summoner: str, region: str = "TW"):
    try:
        opgg = OPGG()
        
        # 相容新舊版本的 Region 寫法（自動匹配大小寫或直接傳入小寫字串）
        reg_upper = region.upper()
        reg_lower = region.lower()
        if hasattr(Region, reg_upper):
            target_region = getattr(Region, reg_upper)
        elif hasattr(Region, reg_lower):
            target_region = getattr(Region, reg_lower)
        else:
            target_region = reg_lower

        results = opgg.search(summoner, target_region)
        
        if not results:
            raise HTTPException(status_code=404, detail="找不到該玩家，請確認格式為「名稱#標籤」")
        
        player = results[0] if isinstance(results, list) else results
        return {
            "name": getattr(player, "name", summoner),
            "level": getattr(player, "level", "N/A"),
            "tier_info": str(getattr(player, "solo_tier_info", "無牌位")),
            "raw_data": str(player)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

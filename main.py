from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from opgg.opgg import OPGG
from opgg.params import Region

app = FastAPI()

# 允許你的 GitHub Pages 前端網頁跨網域呼叫此 API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 上線後建議改成你的 github.io 網址
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/search")
def search_player(summoner: str, region: str = "TW"):
    try:
        opgg = OPGG()
        region_enum = getattr(Region, region.upper(), Region.TW)
        results = opgg.search(summoner, region_enum)
        
        if not results:
            raise HTTPException(status_code=404, detail="找不到該玩家，請確認名稱與標籤格式（例如：玩家名稱#TW2）")
        
        # 取出第一筆最符合的玩家資料並整理回傳
        player = results[0]
        return {
            "name": getattr(player, "name", summoner),
            "level": getattr(player, "level", "N/A"),
            "tier_info": str(getattr(player, "solo_tier_info", "無牌位")),
            "raw_data": str(player) # 視實際需求可進一步拆解勝場、敗場、KDA等欄位
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

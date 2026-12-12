"""
웹 서버: 화면(static/index.html)과 분석 엔진(engine.py)을 연결합니다.

내 컴퓨터에서 실행: uvicorn main:app --reload
브라우저에서 열기: http://127.0.0.1:8000
"""
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

import engine

app = FastAPI(title="리버풀 선발 승률 예측")

LIVERPOOL_ID = 31


def team_detail(team):
    """구단 정보 + 선발 11명의 이름·시장가치"""
    xi = []
    for p in team["xi"]:
        info = engine.PLAYERS.get(p["player_id"])
        xi.append(
            {
                "player_id": p["player_id"],
                "slot": p["position"],  # 그 경기에서 맡은 자리
                "name": info["name"] if info else "알 수 없음",
                "position": info["position"] if info else "",
                "market_value_m": info["market_value_m"] if info else None,
            }
        )
    ids = [p["player_id"] for p in team["xi"]]
    return {
        "club_id": team["club_id"],
        "name": team["name"],
        "league": team["league"],
        "date": team["date"],
        "xi": xi,
        "power": round(engine.team_power(ids), 1),
        "value": round(engine.team_value(ids), 1),
    }


@app.get("/")
def home():
    return FileResponse("static/index.html")


@app.get("/api/info")
def info():
    return {"model": engine.MODEL, "data_source": engine.SOURCE, "players": len(engine.PLAYERS)}


@app.get("/api/teams")
def teams():
    """상대팀 고르기용 목록"""
    rows = [{"club_id": t["club_id"], "name": t["name"], "league": t["league"]} for t in engine.TEAMS]
    return sorted(rows, key=lambda t: (t["league"], t["name"]))


@app.get("/api/team/{club_id}")
def team(club_id: int):
    for t in engine.TEAMS:
        if t["club_id"] == club_id:
            return team_detail(t)
    raise HTTPException(404, "구단을 찾을 수 없습니다")


@app.get("/api/players")
def players(position: str = "", q: str = "", limit: int = 40):
    """교체할 선수 찾기: 포지션과 이름으로 거르고 시장가치 높은 순"""
    rows = list(engine.PLAYERS.values())
    if position:
        rows = [p for p in rows if p["position"] == position]
    if q:
        rows = [p for p in rows if q.lower() in p["name"].lower()]
    rows.sort(key=lambda p: p["market_value_m"], reverse=True)
    return rows[:limit]


class Match(BaseModel):
    home_ids: list[int]
    away_ids: list[int]


@app.post("/api/predict")
def predict(m: Match):
    prob, gap = engine.predict_win(m.home_ids, m.away_ids)
    return {
        "home_win": prob,
        "gap": gap,
        "home_power": round(engine.team_power(m.home_ids), 1),
        "away_power": round(engine.team_power(m.away_ids), 1),
        "home_value": round(engine.team_value(m.home_ids), 1),
        "away_value": round(engine.team_value(m.away_ids), 1),
    }

"""
분석 엔진: 노트북 질문 8의 team_power, predict_win을 웹에서 쓰도록 옮긴 파일

데이터는 두 곳 중 하나에서 읽습니다.
  - Supabase 환경변수(SUPABASE_URL, SUPABASE_KEY)가 있으면 Supabase의 players 테이블
  - 없으면 app_data/players.csv (내 컴퓨터에서 실행할 때)
"""
import csv
import json
import math
import os
from pathlib import Path

import httpx

APP_DATA = Path(__file__).parent / "app_data"

MODEL = json.load(open(APP_DATA / "model.json", encoding="utf-8"))
TEAMS = json.load(open(APP_DATA / "teams.json", encoding="utf-8"))

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")


def load_players():
    """선수 목록을 {player_id: 선수 정보} 딕셔너리로 읽어 옵니다."""
    if SUPABASE_URL and SUPABASE_KEY:
        rows, start, step = [], 0, 1000
        headers = {"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}"}
        while True:  # Supabase는 한 번에 1,000행까지 주므로 나눠서 받기
            r = httpx.get(
                f"{SUPABASE_URL}/rest/v1/players",
                params={"select": "*", "order": "player_id"},
                headers={**headers, "Range": f"{start}-{start + step - 1}"},
                timeout=20,
            )
            r.raise_for_status()
            rows += r.json()
            if len(r.json()) < step:
                break
            start += step
        source = "supabase"
    else:
        with open(APP_DATA / "players.csv", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        source = "csv"

    players = {}
    for r in rows:
        players[int(r["player_id"])] = {
            "player_id": int(r["player_id"]),
            "name": r["name"],
            "position": r["position"],
            "sub_position": r.get("sub_position") or "",
            "club": r.get("current_club_name") or "",
            "age": float(r["age"]) if r.get("age") not in (None, "") else None,
            "market_value_m": float(r["market_value_m"]),
        }
    return players, source


PLAYERS, SOURCE = load_players()


def team_power(ids):
    """질문 3·8: 선발 11명의 평균 시장가치 (시장가치가 없는 선수는 빼고 평균)"""
    values = [PLAYERS[i]["market_value_m"] for i in ids if i in PLAYERS]
    return sum(values) / len(values) if values else 0.0


def team_value(ids):
    """선발 11명의 시장가치 합계 (화면에 보여 줄 '선발 가치')"""
    return sum(PLAYERS[i]["market_value_m"] for i in ids if i in PLAYERS)


def predict_win(home_ids, away_ids):
    """질문 7·8: 홈팀이 이길 확률

    노트북의 model.predict_proba와 같은 계산입니다.
    확률 = 1 / (1 + e^-(절편 + 계수 × 전력 차이))
    """
    gap = team_power(home_ids) - team_power(away_ids)
    z = MODEL["intercept"] + MODEL["coef"] * gap
    return round(1 / (1 + math.exp(-z)), 3), round(gap, 1)

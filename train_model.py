"""
승률 예측 모델 학습 스크립트 (session_13_1 질문 1~8을 한 파일로 정리)

노트북에서 한 단계씩 실행했던 코드를 그대로 이어 붙였습니다.
실행하면 웹 서비스가 쓰는 파일 3개를 app_data/ 폴더에 만듭니다.

  model.json    로지스틱 회귀의 계수와 절편 (질문 6~7)
  players.csv   선수 목록과 시장가치 (질문 3)
  teams.json    구단마다 가장 최근 경기의 선발 11명 (질문 2, 8)

실행: python train_model.py ../data
"""
import json
import sys
from pathlib import Path

import pandas as pd
from sklearn.linear_model import LogisticRegression

DATA = Path(sys.argv[1] if len(sys.argv) > 1 else "../data")
OUT = Path(__file__).parent / "app_data"
OUT.mkdir(exist_ok=True)

# 질문 1. 홈팀이 이겼는가 (1 = 홈 승)
games = pd.read_csv(DATA / "session_13_1_games.csv")
games["home_win"] = (games["home_club_goals"] > games["away_club_goals"]).astype(int)

# 질문 2. 경기마다 선발 11명
cols = ["game_id", "club_id", "player_id", "player_name", "type", "position"]
lineups = pd.read_csv(DATA / "session_13_1_game_lineups.csv", usecols=cols)
xi = lineups[lineups["type"] == "starting_lineup"]

# 질문 3. 선발 11명의 평균 시장가치 = 팀 전력
players = pd.read_csv(DATA / "session_13_1_player_stats.csv")
xi = xi.merge(players[["player_id", "market_value_m"]], on="player_id", how="left")
power = xi.groupby(["game_id", "club_id"])["market_value_m"].mean().reset_index(name="power")

# 질문 4. 홈 전력 - 원정 전력 = 전력 차이
home = power.rename(columns={"club_id": "home_club_id", "power": "home_power"})
away = power.rename(columns={"club_id": "away_club_id", "power": "away_power"})
df = games.merge(home, on=["game_id", "home_club_id"]).merge(away, on=["game_id", "away_club_id"])
df["diff"] = df["home_power"] - df["away_power"]

# 질문 5. 과거(2021~2023)로 배우고 미래(2024~2025)로 시험
train = df[df["season"] <= 2023]
test = df[df["season"] >= 2024]

# 질문 6. 로지스틱 회귀
model = LogisticRegression()
model.fit(train[["diff"]], train["home_win"])
train_acc = model.score(train[["diff"]], train["home_win"])
test_acc = model.score(test[["diff"]], test["home_win"])
print("학습 정확도", round(train_acc, 3), "/ 테스트 정확도", round(test_acc, 3))

# 질문 7. 계수와 절편 저장 → 웹에서는 이 두 숫자로 확률을 계산합니다
coef = float(model.coef_[0][0])
intercept = float(model.intercept_[0])
print("계수", round(coef, 4), "/ 절편", round(intercept, 4))
json.dump(
    {
        "coef": coef,
        "intercept": intercept,
        "train_acc": round(train_acc, 3),
        "test_acc": round(test_acc, 3),
        "train_games": len(train),
        "test_games": len(test),
    },
    open(OUT / "model.json", "w"),
    ensure_ascii=False,
    indent=2,
)

# 질문 8. 구단마다 가장 최근 경기의 선발 11명
last_game = xi.merge(games[["game_id", "date"]], on="game_id")
last_game = last_game.sort_values("date").groupby("club_id")["game_id"].last()
clubs = pd.read_csv(DATA / "session_13_1_clubs.csv")[["club_id", "name", "domestic_competition_id"]]

teams = []
for club_id, game_id in last_game.items():
    rows = xi[(xi["game_id"] == game_id) & (xi["club_id"] == club_id)]
    info = clubs[clubs["club_id"] == club_id]
    game_date = games.loc[games["game_id"] == game_id, "date"].iloc[0]
    # 2025-26 시즌에 뛴 구단만 (강등된 구단은 빼기)
    if len(rows) != 11 or info.empty or game_date < "2025-08-01":
        continue
    teams.append(
        {
            "club_id": int(club_id),
            "name": info["name"].iloc[0],
            "league": info["domestic_competition_id"].iloc[0],
            "game_id": int(game_id),
            "date": game_date,
            "xi": [
                {"player_id": int(r.player_id), "position": r.position}
                for r in rows.itertuples()
            ],
        }
    )
json.dump(teams, open(OUT / "teams.json", "w"), ensure_ascii=False, indent=1)

keep = ["player_id", "name", "position", "sub_position", "current_club_name", "age", "market_value_m"]
players[keep].dropna(subset=["market_value_m"]).to_csv(OUT / "players.csv", index=False)

# 확인: 질문 8의 리버풀 vs 맨시티 예측이 그대로 나오는지
def team_power(ids):
    return players[players["player_id"].isin(ids)]["market_value_m"].mean()

def predict_win(home_ids, away_ids):
    gap = team_power(home_ids) - team_power(away_ids)
    return round(model.predict_proba(pd.DataFrame({"diff": [gap]}))[0, 1], 3)

lfc_xi = list(xi[(xi["game_id"] == 4626172) & (xi["club_id"] == 31)]["player_id"])
city_xi = list(xi[(xi["game_id"] == 4626173) & (xi["club_id"] == 281)]["player_id"])
print("리버풀 홈 vs 맨시티", predict_win(lfc_xi, city_xi))
print("구단", len(teams), "개 / 선수", len(players), "명 저장 완료")

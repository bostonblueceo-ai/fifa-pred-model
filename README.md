# 리버풀 선발 승률 예측

선발 11명의 시장가치로 팀 전력을 계산하고, 로지스틱 회귀로 경기 승률을 예측하는 웹 서비스입니다.
FIFA 데이터 분석 수업의 승률 예측 모델(질문 1~8)을 웹으로 옮겼습니다.

배포 주소: https://web-production-c3a380a9.up.railway.app

## 파일 구성
| 파일 | 하는 일 |
|---|---|
| train_model.py | 노트북 질문 1~8을 한 파일로 정리. 실행하면 app_data/에 모델과 데이터를 저장 |
| engine.py | 분석 엔진. team_power, predict_win (질문 8) |
| main.py | 웹 서버(FastAPI). 화면과 엔진을 연결 |
| static/index.html | 화면. 선수 교체, 상대팀 선택, 승률 표시 |
| app_data/ | 학습된 모델(model.json), 선수 목록(players.csv), 구단별 선발(teams.json) |

## 내 컴퓨터에서 실행
```bash
pip install -r requirements.txt
uvicorn main:app --reload
```
브라우저에서 http://127.0.0.1:8000 을 엽니다.

## 모델 다시 학습
원본 CSV 4개가 있는 폴더를 넘겨 줍니다(원본 데이터는 용량이 커서 저장소에 올리지 않습니다).
```bash
pip install pandas scikit-learn
python train_model.py ../data
```

## 배포 (Railway)
GitHub 저장소를 Railway에 연결하면 Procfile의 명령으로 서버가 켜집니다. push할 때마다 자동으로 다시 배포됩니다.

## Supabase 연결 (선택)
1. supabase/schema.sql을 SQL Editor에서 실행
2. app_data/players.csv를 players 테이블에 Import
3. Railway Variables에 SUPABASE_URL, SUPABASE_KEY 추가 → 화면 아래에 "선수 데이터 Supabase"로 바뀝니다

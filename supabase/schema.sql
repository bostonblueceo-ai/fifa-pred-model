-- Supabase SQL Editor에 붙여 넣고 Run
create table if not exists players (
  player_id        bigint primary key,
  name             text not null,
  position         text,
  sub_position     text,
  current_club_name text,
  age              real,
  market_value_m   real not null
);

-- 누구나 읽기만 할 수 있게 (쓰기는 막힘)
alter table players enable row level security;
drop policy if exists "public read" on players;
create policy "public read" on players for select using (true);

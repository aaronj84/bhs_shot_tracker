-- Club visitation seed: returning Brighton players + known club schedules.
-- Source roster: 2026 JV/Varsity (Class of 2027 excluded).
-- Safe to re-run: skips existing rows; schedule rows use fixed UUIDs.

-- ---------------------------------------------------------------------------
-- Club players for all returning Varsity/JV (exact public.players names)
-- ---------------------------------------------------------------------------
insert into public.club_players (name, short_name)
select v.name, v.short_name
from (values
  ('Abigail Platz', 'Abby'),
  ('Abigail Tait', null),
  ('Alegra Frye', null),
  ('Ariana Mlikota', 'Ari'),
  ('Audrey Curry', null),
  ('Avery Christensen', null),
  ('Caroline Sadler', null),
  ('Charlotte McKinney', 'Charli'),
  ('Finley Thomas', 'Finley'),
  ('Grace Slagle', 'Grace'),
  ('Hadlee Winegar', null),
  ('Jane Erickson', null),
  ('Jane Thackeray', 'Jane'),
  ('Jaqueline Scott', 'Jackie'),
  ('Jocelyn Waddoups', null),
  ('Lyla Thomas', 'Lyla'),
  ('Michi Matsumori', null),
  ('Olivia West', null),
  ('Paisley Beckstead', null),
  ('Ruby Beckstead', null),
  ('Samantha Wood', 'Sam'),
  ('Savanna Zenger', 'Savvy'),
  ('Sierra Smith', null),
  ('Sophi Samani', null),
  ('Susie Soffe', null),
  ('Svea Johnson', null)
) as v(name, short_name)
where not exists (
  select 1 from public.club_players cp where cp.name = v.name
);

-- Link club players to shot-tracker players when names match
insert into public.club_player_links (player_id, club_player_id)
select p.id, cp.id
from public.club_players cp
join public.players p on p.name = cp.name
where cp.name in (
  'Abigail Platz', 'Abigail Tait', 'Alegra Frye', 'Ariana Mlikota', 'Audrey Curry',
  'Avery Christensen', 'Caroline Sadler', 'Charlotte McKinney', 'Finley Thomas',
  'Grace Slagle', 'Hadlee Winegar', 'Jane Erickson', 'Jane Thackeray',
  'Jaqueline Scott', 'Jocelyn Waddoups', 'Lyla Thomas', 'Michi Matsumori',
  'Olivia West', 'Paisley Beckstead', 'Ruby Beckstead', 'Samantha Wood',
  'Savanna Zenger', 'Sierra Smith', 'Sophi Samani', 'Susie Soffe', 'Svea Johnson'
)
and not exists (
  select 1 from public.club_player_links l
  where l.player_id = p.id or l.club_player_id = cp.id
);

-- ---------------------------------------------------------------------------
-- Known club teams / competitions / schedule sources
-- ---------------------------------------------------------------------------
insert into public.club_teams (id, organization_name, team_name, age_group, gender_division, normalized_name, active)
values
  ('b2000000-0000-4000-8000-000000000001', 'Utah Avalanche', 'Avalanche ECNL G2009/10', 'U17', 'Girls', 'avalanche ecnl g2009/10', true),
  ('b2000000-0000-4000-8000-000000000002', 'La Roca FC', 'La Roca FC ECNL G2010/11', 'U16', 'Girls', 'la roca fc ecnl g2010/11', true),
  ('b2000000-0000-4000-8000-000000000003', 'La Roca', 'La Roca DPL', 'U16/U17', 'Girls', 'la roca dpl', true)
on conflict (id) do update set
  team_name = excluded.team_name,
  age_group = excluded.age_group,
  gender_division = excluded.gender_division,
  normalized_name = excluded.normalized_name;

insert into public.club_competitions (id, name, competition_type, organizer, season_year, status, website)
values
  ('c2000000-0000-4000-8000-000000000001', 'Northwest Girls U17 ECNL', 'league', 'ECNL', 2024, 'active', 'https://theecnl.com'),
  ('c2000000-0000-4000-8000-000000000002', 'Northwest Girls U16 ECNL', 'league', 'ECNL', 2024, 'active', 'https://theecnl.com'),
  ('c2000000-0000-4000-8000-000000000003', 'DPL (Discovery Player League)', 'league', 'US Club Soccer', 2024, 'active', 'https://www.usclubsoccer.org/dpl')
on conflict (id) do update set
  name = excluded.name,
  season_year = excluded.season_year;

insert into public.club_team_competitions (id, club_team_id, club_competition_id, enrollment_status)
values
  ('d2000000-0000-4000-8000-000000000001', 'b2000000-0000-4000-8000-000000000001', 'c2000000-0000-4000-8000-000000000001', 'enrolled'),
  ('d2000000-0000-4000-8000-000000000002', 'b2000000-0000-4000-8000-000000000002', 'c2000000-0000-4000-8000-000000000002', 'enrolled'),
  ('d2000000-0000-4000-8000-000000000003', 'b2000000-0000-4000-8000-000000000003', 'c2000000-0000-4000-8000-000000000003', 'enrolled')
on conflict (club_team_id, club_competition_id) do nothing;

-- Ariana and Samantha currently share the same ECNL schedule URL (confirm later).
insert into public.club_schedule_sources (id, club_team_competition_id, source_url, provider, enabled, sync_status, parser_config)
values
  (
    'e2000000-0000-4000-8000-000000000001',
    'd2000000-0000-4000-8000-000000000001',
    'https://theecnl.com/sports/2023/8/8/ECNLG_0808235238.aspx',
    'html',
    true,
    'idle',
    '{"adapter": "generic_table"}'::jsonb
  ),
  (
    'e2000000-0000-4000-8000-000000000002',
    'd2000000-0000-4000-8000-000000000002',
    'https://theecnl.com/sports/2023/8/8/ECNLG_0808235238.aspx',
    'html',
    true,
    'idle',
    '{"adapter": "generic_table"}'::jsonb
  ),
  (
    'e2000000-0000-4000-8000-000000000003',
    'd2000000-0000-4000-8000-000000000003',
    'https://system.gotsport.com/org_event/events/51974/schedules?team=3919109',
    'html',
    true,
    'idle',
    '{"adapter": "generic_table"}'::jsonb
  )
on conflict (id) do update set
  source_url = excluded.source_url,
  enabled = excluded.enabled;

insert into public.club_player_affiliations (club_player_id, club_team_id, active, season_label)
select cp.id, x.team_id, true, x.season_label
from (values
  ('Ariana Mlikota', 'b2000000-0000-4000-8000-000000000001'::uuid, '2024-25 ECNL'),
  ('Samantha Wood', 'b2000000-0000-4000-8000-000000000002'::uuid, '2024-25 ECNL'),
  ('Lyla Thomas', 'b2000000-0000-4000-8000-000000000003'::uuid, '2024-25 DPL')
) as x(player_name, team_id, season_label)
join public.club_players cp on cp.name = x.player_name
where not exists (
  select 1 from public.club_player_affiliations a
  where a.club_player_id = cp.id and a.club_team_id = x.team_id and a.active
);

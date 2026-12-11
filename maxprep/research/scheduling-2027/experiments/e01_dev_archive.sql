-- Read-only capture of the public-score rows used by freeze_e01_graph.py.
-- Run against DEV. A later capture may differ; offline E01 uses the frozen CSVs.
select jsonb_build_object(
  'project', 'fmiymqnfezkqagpbrmoi',
  'source', 'DEV public.mp_games and public.mp_teams',
  'season', 'Utah girls varsity soccer fall 2026',
  'game_columns', jsonb_build_array(
    'game_id', 'date', 'home_team_id', 'away_team_id', 'home_score', 'away_score',
    'pk_winner_team_id', 'is_forfeit', 'is_deleted', 'neutral', 'source_url', 'ingested_at'
  ),
  'games', (
    select jsonb_agg(jsonb_build_array(
      game_id, played_on, home_team_id, away_team_id, home_score, away_score,
      pk_winner_team_id, is_forfeit, is_deleted, neutral, source_url, ingested_at
    ) order by played_on, game_id)
    from public.mp_games
    where played_on between '2026-08-03' and '2026-11-27'
  ),
  'team_columns', jsonb_build_array(
    'team_id', 'team', 'export_state', 'export_class', 'export_region', 'maxpreps_slug'
  ),
  'teams', (
    select jsonb_agg(jsonb_build_array(
      t.team_id, t.display_name, t.state, t.classification, t.region, t.maxpreps_slug
    ) order by t.team_id)
    from public.mp_teams t
    where exists (
      select 1
      from public.mp_games g
      where g.played_on between '2026-08-03' and '2026-11-27'
        and t.team_id in (g.home_team_id, g.away_team_id)
    )
  )
) as archive;

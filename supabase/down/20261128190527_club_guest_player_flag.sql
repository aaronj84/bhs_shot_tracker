-- Rollback guest player flag

drop index if exists public.club_player_affiliations_guest_idx;

alter table public.club_player_affiliations
  drop column if exists is_guest_player;

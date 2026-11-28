-- Add guest player flag to club_player_affiliations
-- Guest players are tracked for informational purposes (e.g., occasional appearances)
-- but may not warrant a full field visit commitment.

alter table public.club_player_affiliations
  add column if not exists is_guest_player boolean not null default false;

comment on column public.club_player_affiliations.is_guest_player is
  'True if player occasionally guest-plays for this team rather than being a regular member. Used to flag games worth checking on before attending.';

-- Index for filtering guest players
create index if not exists club_player_affiliations_guest_idx
  on public.club_player_affiliations (is_guest_player) where is_guest_player;

# Adding Player Club Schedules

**Status:** Do not run the script or the SQL seed yet. First update the Google Sheet `BHS - 2027 - Club - Player Assignments` (see [`club-google-sheets-setup.md`](club-google-sheets-setup.md) and [`club-returning-players.md`](club-returning-players.md)). Return here after that sheet has the club info.

This document describes how to add club schedules for Brighton players to the shot tracker.

## Players with known club schedules

Shot-tracker names (exact):

- **Ariana Mlikota** - Avalanche ECNL G2009/10, Northwest Girls U17
  - Schedule: https://theecnl.com/sports/2023/8/8/ECNLG_0808235238.aspx
- **Samantha Wood** - La Roca FC ECNL G2010/11, Northwest Girls U16
  - Schedule: https://theecnl.com/sports/2023/8/8/ECNLG_0808235238.aspx
- **Lyla Thomas** - La Roca DPL, U16/U17
  - Schedule: https://system.gotsport.com/org_event/events/51974/schedules?team=3919109

For the full list of returning players to track (Class of 2027 excluded), see [`club-returning-players.md`](club-returning-players.md) and [`club-player-assignments-template.csv`](club-player-assignments-template.csv).

## Methods

### Method 1: Node.js Script (Recommended for DEV)

Use the automated script that safely upserts all data:

```bash
# Dry-run (shows what would be created, doesn't write):
SHOTS_SUPABASE_URL=<dev-url> SHOTS_SUPABASE_ANON_KEY=<dev-key> \
  node scripts/add-ari-sam-schedules.mjs

# Apply to DEV database:
SHOTS_SUPABASE_URL=<dev-url> SHOTS_SUPABASE_ANON_KEY=<dev-key> \
  node scripts/add-ari-sam-schedules.mjs --apply
```

The script will:
1. Create the players in `public.players` (if they don't exist)
2. Create corresponding `club_players` entries
3. Link them via `club_player_links`
4. Create the club teams (Avalanche ECNL G2009/10, La Roca FC ECNL G2010/11, La Roca DPL)
5. Create the competitions (Northwest Girls U17/U16 ECNL, DPL)
6. Link teams to competitions
7. Add schedule sources (HTML provider with ECNL and GotSport URLs)
8. Create player affiliations

### Method 2: SQL File (For SQL Editor)

Run the SQL file in the Supabase SQL Editor (DEV project):

```bash
supabase/seed_ari_sam_club_schedules.sql
```

This contains the same logic as the Node.js script but as pure SQL INSERT statements.

### Method 3: Manual Entry (Via Club Data UI)

1. Navigate to `#club-data` in the shot tracker
2. Enter your staff PIN
3. Add the teams, competitions, players, and schedule sources manually through the UI

## Schedule Synchronization

After adding the schedule sources, the system will:
- Automatically sync schedules every 6 hours via the `club-sync-worker` cron job
- Or, manually trigger sync from the **Club Data** page by clicking "Sync Now"

The HTML parser will attempt to scrape the ECNL schedule pages. If the parser needs adjustment for the ECNL format, the `parser_config` in `club_schedule_sources` can be updated with a specific adapter.

## Verifying the Data

After adding, verify in the app:
1. Go to `#club-agenda` to see upcoming games
2. Filter by player name (Ari, Sam, or Lyla) to see their specific schedules
3. Check `#club-data` to verify teams, competitions, and sources are set up correctly

## Notes

- Ariana and Samantha currently reference the same ECNL schedule URL. You may need to update with team-specific URLs once confirmed.
- Lyla's schedule uses GotSport (different from ECNL). The HTML parser may need a GotSport-specific adapter.
- The script is safe to re-run - it will skip existing records
- Schedule URLs use the `html` provider with `generic_table` adapter - this may need adjustment based on actual page structures

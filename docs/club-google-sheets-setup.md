# Google Sheets for Club Player Assignments

Use Google Sheets to maintain club player assignments with guest play tracking. This allows you to easily manage which Brighton players play for which club teams, and flag occasional guest appearances (e.g., Makenna guest playing for La Roca ECRL).

## Why Google Sheets?

- **Easy to maintain**: Update assignments in a familiar spreadsheet interface
- **Shareable**: Multiple coaches can view or edit with appropriate permissions
- **Guest play tracking**: Flag players who occasionally guest play for teams
- **Automatic sync**: The club visitation system can periodically fetch updates from your published sheet

## Sheet Setup

### 1. Create Your Google Sheet

Create a new Google Sheet with these columns (column order matters).

**File Naming Convention:**

Name your Google Drive file following the BHS standard:

```
BHS - 2027 - Club - Player Assignments
```

**Standard Format:** `BHS - <year> - <segment> - <purpose>`
- **Title Case** with ` - ` (space, hyphen, space) as the delimiter between parts
- `<year>`: Season year (e.g., 2027)
- `<segment>`: "Club" for cross-team sheets spanning multiple club teams
- `<purpose>`: What the sheet holds (e.g., Player Assignments)

**Note:** This is the Drive file name. The in-database competition name (referenced below) can be different (e.g., "Brighton Club Player Assignments").

**Sheet Columns:**

| Column | Required | Description | Example |
|--------|----------|-------------|---------|
| `player_name` | Yes | Brighton player's full name (must match shot tracker) | `Ariana Mlikota` |
| `short_name` | No | Preferred short name | `Ari` |
| `club_organization` | Yes | Club organization name | `La Roca` |
| `club_team` | Yes | Full team name | `La Roca ECRL G2009` |
| `age_group` | No | Age group | `U17` |
| `gender` | No | Gender division | `Girls` |
| `competition` | No | Competition/league name | `ECRL` |
| `season_label` | No | Season label | `2024-25 ECRL` |
| `is_guest_player` | No | Guest play flag: `yes`, `true`, `1`, or empty | `yes` |
| `notes` | No | Additional notes | `Plays when available` |

### Example Sheet

Start from [`club-player-assignments-template.csv`](club-player-assignments-template.csv) (61 returning players from the 2026 rosters; Class of 2027 excluded). Sample rows:

| player_name | short_name | club_organization | club_team | age_group | competition | is_guest_player | notes |
|-------------|------------|-------------------|-----------|-----------|-------------|-----------------|-------|
| Ariana Mlikota | Ari | Utah Avalanche | Avalanche ECNL G2009/10 | U17 | Northwest Girls U17 ECNL | | Class of 2028 |
| Samantha Wood | Sam | La Roca FC | La Roca FC ECNL G2010/11 | U16 | Northwest Girls U16 ECNL | | Class of 2029 |
| Lyla Thomas | Lyla | La Roca | La Roca DPL | U16/U17 | DPL | | Class of 2029 |
| Makenna Karr | | | | | | yes | Guest-play candidate — check before attending |

See [`club-returning-players.md`](club-returning-players.md) for the full include/exclude list and roster source.

### 2. Publish the Sheet as CSV

1. In your Google Sheet, go to **File → Share → Publish to web**
2. Under **Link**, select:
   - **Sheet**: Choose the specific sheet tab (e.g., "Club Assignments")
   - **Format**: Select **Comma-separated values (.csv)**
3. Click **Publish**
4. Copy the published CSV URL (looks like `https://docs.google.com/spreadsheets/d/e/.../pub?gid=...&single=true&output=csv`)

**Important:** Only publish the specific sheet tab you want to use, not the entire spreadsheet.

### 3. Add as a Schedule Source in the Database

You have two options:

#### Option A: Via Club Data UI (Recommended)

1. Navigate to `#club-data` in the shot tracker
2. Enter your staff PIN
3. Go to the **Sources** section
4. Click **Add Source**
5. Fill in:
   - **Team/Competition**: Select or create a placeholder (e.g., "Brighton Club Player Assignments")
     - _Note: This is the in-database name, not the Drive file name_
   - **Source URL**: Paste your published Google Sheets CSV URL
   - **Provider**: Select `csv`
   - **Parser Config**: 
     ```json
     {
       "player_column_map": {
         "player_name": "player_name",
         "short_name": "short_name",
         "club_organization": "club_organization",
         "club_team": "club_team",
         "is_guest_player": "is_guest_player"
       }
     }
     ```
6. Enable the source and save

#### Option B: Via SQL

```sql
-- First, create a placeholder competition for player assignments
-- Note: This is the in-database name, not the Drive file name
insert into public.club_competitions (name, competition_type, season_year, status)
values ('Brighton Club Player Assignments', 'other', 2024, 'active')
returning id;

-- Use the returned ID in the next step
insert into public.club_schedule_sources (
  club_team_competition_id,
  source_url,
  provider,
  enabled,
  sync_status,
  parser_config
)
values (
  '<your_team_competition_id>',
  'https://docs.google.com/spreadsheets/d/e/.../pub?...&output=csv',
  'csv',
  true,
  'idle',
  '{
    "player_column_map": {
      "player_name": "player_name",
      "short_name": "short_name",
      "club_organization": "club_organization",
      "club_team": "club_team",
      "is_guest_player": "is_guest_player"
    }
  }'::jsonb
);
```

## How It Works

### Automatic Sync

The club sync worker runs every 6 hours and will:

1. Fetch the published CSV from Google Sheets
2. Parse player assignments
3. Create/update:
   - `club_players` entries
   - `club_teams` entries (if they don't exist)
   - `club_player_affiliations` with the `is_guest_player` flag
4. Link to shot tracker `players` when names match exactly

### Manual Sync

Trigger a sync immediately from Club Data:
1. Go to `#club-data`
2. Click **Sync Now**

### Guest Player Display

In the Club Agenda view (`#club-agenda`):
- Games with guest players will be visually distinguished
- Filter by player shows both regular and guest appearances
- Guest player indicator helps prioritize which games to attend

## Best Practices

### Naming Consistency

**Critical:** Player names in the Google Sheet must exactly match names in the shot tracker's `players` table:
- Same capitalization
- Same spacing
- Same spelling
- No extra characters

If names don't match, the system will create a club player record but won't link it to the shot tracker player.

### Regular Updates

- Update the Google Sheet whenever:
  - A player joins or leaves a club team
  - Guest play status changes
  - Competition information changes
- Changes propagate automatically within 6 hours (or immediately via manual sync)

### Guest Play Guidelines

Mark a player as `is_guest_player = yes` when:
- They occasionally play for a team (not regular roster)
- Worth checking game attendance, but not a priority
- Status may change game-to-game

Do NOT mark as guest player when:
- Player is on the regular roster
- Player plays most/all games for the team

### Sheet Permissions

Recommended permissions:
- **Viewer**: Anyone with the link (safe, since you're publishing anyway)
- **Editor**: Only coaches who maintain assignments
- **Published link**: Can remain public (contains no sensitive information)

## Troubleshooting

### "Failed to sync" Error

**Check:**
1. Published CSV URL is accessible (open in browser to verify)
2. Sheet is published (not just shared)
3. Format is set to CSV, not web page
4. Column headers exactly match expected names

### Players Not Linking

**Check:**
1. Player names in Google Sheet exactly match shot tracker
2. Player exists in `public.players` table
3. No typos or extra spaces in names

### No Games Showing for Player

**Possible reasons:**
1. Club team hasn't had schedules synced yet
2. Team needs a separate schedule source (this sheet only manages assignments, not game schedules)
3. Competition/team names don't match game records

Remember: This Google Sheet manages **player assignments**. You still need schedule sources (ICS, HTML, or other CSV) to import actual game schedules for each club team.

## Migration

To enable the guest player feature on your database:

```bash
# Apply the migration
npm run db:up
```

This adds the `is_guest_player` column to the `club_player_affiliations` table.

## Support

For issues or questions:
1. Check the sync logs in Club Data → Sync Runs
2. Verify CSV is accessible by opening the URL directly
3. Check parser_config matches your column headers

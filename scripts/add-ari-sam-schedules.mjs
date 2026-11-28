#!/usr/bin/env node
/**
 * Seed club visitation players / known club schedules.
 *
 * - Ensures club_players (+ optional shot-tracker links) for all returning
 *   Varsity/JV players (Class of 2027 excluded).
 * - Seeds club teams, competitions, schedule sources, and affiliations for
 *   players with known club assignments (Ariana, Samantha, Lyla).
 *
 * Fresh/Soph Blue & Orange names live in the Google Sheet template only until
 * they appear in public.players.
 *
 * Usage:
 *   # Dry-run (reads, does not write):
 *   SHOTS_SUPABASE_URL=... SHOTS_SUPABASE_ANON_KEY=... \
 *     node scripts/add-ari-sam-schedules.mjs
 *
 *   # Apply to database:
 *   SHOTS_SUPABASE_URL=... SHOTS_SUPABASE_ANON_KEY=... \
 *     node scripts/add-ari-sam-schedules.mjs --apply
 */

import { createClient } from "@supabase/supabase-js";

const PROD_REF = "sczdnalqmymhdornhkbn";

/** Returning Varsity/JV (Class of 2028–2030). Exact public.players names. */
const TRACKED_PLAYERS = [
  { name: "Abigail Platz", shortName: "Abby" },
  { name: "Abigail Tait", shortName: null },
  { name: "Alegra Frye", shortName: null },
  { name: "Ariana Mlikota", shortName: "Ari" },
  { name: "Audrey Curry", shortName: null },
  { name: "Avery Christensen", shortName: null },
  { name: "Caroline Sadler", shortName: null },
  { name: "Charlotte McKinney", shortName: "Charli" },
  { name: "Finley Thomas", shortName: "Finley" },
  { name: "Grace Slagle", shortName: "Grace" },
  { name: "Hadlee Winegar", shortName: null },
  { name: "Jane Erickson", shortName: null },
  { name: "Jane Thackeray", shortName: "Jane" },
  { name: "Jaqueline Scott", shortName: "Jackie" },
  { name: "Jocelyn Waddoups", shortName: null },
  { name: "Lyla Thomas", shortName: "Lyla" },
  { name: "Michi Matsumori", shortName: null },
  { name: "Olivia West", shortName: null },
  { name: "Paisley Beckstead", shortName: null },
  { name: "Ruby Beckstead", shortName: null },
  { name: "Samantha Wood", shortName: "Sam" },
  { name: "Savanna Zenger", shortName: "Savvy" },
  { name: "Sierra Smith", shortName: null },
  { name: "Sophi Samani", shortName: null },
  { name: "Susie Soffe", shortName: null },
  { name: "Svea Johnson", shortName: null },
];

/** Known club teams + schedule URLs. */
const PLAYERS = [
  {
    name: "Ariana Mlikota",
    shortName: "Ari",
    clubTeam: {
      organizationName: "Utah Avalanche",
      teamName: "Avalanche ECNL G2009/10",
      ageGroup: "U17",
      genderDivision: "Girls",
      normalizedName: "avalanche ecnl g2009/10",
    },
    competition: {
      name: "Northwest Girls U17 ECNL",
      competitionType: "league",
      organizer: "ECNL",
      seasonYear: 2024,
      website: "https://theecnl.com",
    },
    scheduleUrl: "https://theecnl.com/sports/2023/8/8/ECNLG_0808235238.aspx",
    seasonLabel: "2024-25 ECNL",
  },
  {
    name: "Samantha Wood",
    shortName: "Sam",
    clubTeam: {
      organizationName: "La Roca FC",
      teamName: "La Roca FC ECNL G2010/11",
      ageGroup: "U16",
      genderDivision: "Girls",
      normalizedName: "la roca fc ecnl g2010/11",
    },
    competition: {
      name: "Northwest Girls U16 ECNL",
      competitionType: "league",
      organizer: "ECNL",
      seasonYear: 2024,
      website: "https://theecnl.com",
    },
    scheduleUrl: "https://theecnl.com/sports/2023/8/8/ECNLG_0808235238.aspx",
    seasonLabel: "2024-25 ECNL",
  },
  {
    name: "Lyla Thomas",
    shortName: "Lyla",
    clubTeam: {
      organizationName: "La Roca",
      teamName: "La Roca DPL",
      ageGroup: "U16/U17",
      genderDivision: "Girls",
      normalizedName: "la roca dpl",
    },
    competition: {
      name: "DPL (Discovery Player League)",
      competitionType: "league",
      organizer: "US Club Soccer",
      seasonYear: 2024,
      website: "https://www.usclubsoccer.org/dpl",
    },
    scheduleUrl: "https://system.gotsport.com/org_event/events/51974/schedules?team=3919109",
    seasonLabel: "2024-25 DPL",
  },
];

function parseArgs() {
  const apply = process.argv.includes("--apply");
  const allowProd = process.argv.includes("--allow-prod");
  return { apply, allowProd };
}

function unwrap(result, label) {
  if (result.error) {
    const msg = result.error.message || String(result.error);
    const missing = /schema cache|does not exist|club_/i.test(msg);
    const hint = missing ? " Club tables are missing. Migrate this project, then re-run." : "";
    throw new Error(`${label}: ${msg}.${hint}`);
  }
  return result.data;
}

async function connect(url, anonKey) {
  // Node 20 has no global WebSocket. Realtime is unused here.
  if (typeof globalThis.WebSocket === "undefined") {
    globalThis.WebSocket = class NoopWebSocket {
      close() {}
      send() {}
      addEventListener() {}
      removeEventListener() {}
    };
  }
  const sb = createClient(url, anonKey, {
    auth: { persistSession: false, autoRefreshToken: false },
    realtime: { transport: globalThis.WebSocket },
  });
  const { error } = await sb.auth.signInAnonymously();
  if (error) {
    throw new Error(
      `Anonymous sign-in failed: ${error.message}. The club tables allow writes for an authenticated session.`
    );
  }
  return sb;
}

async function ensureHighSchoolPlayer(sb, name, shortName, apply, log) {
  const rows = unwrap(
    await sb.from("players").select("id, name, short_name").eq("name", name),
    `query players for ${name}`
  );
  if (rows.length > 0) {
    log(`HS player exists: ${name}`);
    return rows[0].id;
  }
  log(`HS player insert: ${name}`);
  if (!apply) return null;
  const inserted = unwrap(
    await sb.from("players").insert({ name, short_name: shortName }).select("id").single(),
    `insert HS player ${name}`
  );
  return inserted.id;
}

async function ensureClubPlayer(sb, name, shortName, apply, log) {
  const rows = unwrap(
    await sb.from("club_players").select("id, name").eq("name", name),
    `query club_players for ${name}`
  );
  if (rows.length > 0) {
    log(`club player exists: ${name}`);
    return rows[0].id;
  }
  log(`club player insert: ${name}`);
  if (!apply) return null;
  const inserted = unwrap(
    await sb.from("club_players").insert({ name, short_name: shortName }).select("id").single(),
    `insert club player ${name}`
  );
  return inserted.id;
}

async function linkPlayers(sb, playerId, clubPlayerId, apply, log) {
  if (!playerId || !clubPlayerId) {
    log(`player link skip (missing IDs)`);
    return;
  }
  const rows = unwrap(
    await sb
      .from("club_player_links")
      .select("id")
      .or(`player_id.eq.${playerId},club_player_id.eq.${clubPlayerId}`),
    "query club_player_links"
  );
  if (rows.length > 0) {
    log(`player link exists`);
    return;
  }
  log(`player link insert`);
  if (!apply) return;
  unwrap(
    await sb.from("club_player_links").insert({ player_id: playerId, club_player_id: clubPlayerId }),
    "insert club_player_links"
  );
}

async function ensureClubTeam(sb, team, apply, log) {
  const rows = unwrap(
    await sb.from("club_teams").select("id, team_name").eq("team_name", team.teamName),
    `query club_teams for ${team.teamName}`
  );
  if (rows.length > 0) {
    log(`club team exists: ${team.teamName}`);
    return rows[0].id;
  }
  log(`club team insert: ${team.teamName}`);
  if (!apply) return null;
  const inserted = unwrap(
    await sb
      .from("club_teams")
      .insert({
        organization_name: team.organizationName,
        team_name: team.teamName,
        age_group: team.ageGroup,
        gender_division: team.genderDivision,
        normalized_name: team.normalizedName,
        active: true,
      })
      .select("id")
      .single(),
    `insert club team ${team.teamName}`
  );
  return inserted.id;
}

async function ensureCompetition(sb, comp, apply, log) {
  const rows = unwrap(
    await sb.from("club_competitions").select("id, name").eq("name", comp.name),
    `query club_competitions for ${comp.name}`
  );
  if (rows.length > 0) {
    log(`competition exists: ${comp.name}`);
    return rows[0].id;
  }
  log(`competition insert: ${comp.name}`);
  if (!apply) return null;
  const inserted = unwrap(
    await sb
      .from("club_competitions")
      .insert({
        name: comp.name,
        competition_type: comp.competitionType,
        organizer: comp.organizer,
        season_year: comp.seasonYear,
        website: comp.website,
        status: "active",
      })
      .select("id")
      .single(),
    `insert competition ${comp.name}`
  );
  return inserted.id;
}

async function ensureTeamCompetition(sb, teamId, competitionId, apply, log) {
  if (!teamId || !competitionId) {
    log(`team-competition skip (missing IDs)`);
    return null;
  }
  const rows = unwrap(
    await sb
      .from("club_team_competitions")
      .select("id")
      .eq("club_team_id", teamId)
      .eq("club_competition_id", competitionId),
    "query club_team_competitions"
  );
  if (rows.length > 0) {
    log(`team-competition exists`);
    return rows[0].id;
  }
  log(`team-competition insert`);
  if (!apply) return null;
  const inserted = unwrap(
    await sb
      .from("club_team_competitions")
      .insert({
        club_team_id: teamId,
        club_competition_id: competitionId,
        enrollment_status: "enrolled",
      })
      .select("id")
      .single(),
    "insert club_team_competitions"
  );
  return inserted.id;
}

async function ensureScheduleSource(sb, teamCompetitionId, sourceUrl, apply, log) {
  if (!teamCompetitionId) {
    log(`schedule source skip (missing team-competition ID)`);
    return;
  }
  const rows = unwrap(
    await sb
      .from("club_schedule_sources")
      .select("id, source_url")
      .eq("club_team_competition_id", teamCompetitionId)
      .eq("source_url", sourceUrl),
    "query club_schedule_sources"
  );
  if (rows.length > 0) {
    log(`schedule source exists: ${sourceUrl}`);
    return;
  }
  log(`schedule source insert: ${sourceUrl}`);
  if (!apply) return;
  unwrap(
    await sb.from("club_schedule_sources").insert({
      club_team_competition_id: teamCompetitionId,
      source_url: sourceUrl,
      provider: "html",
      enabled: true,
      sync_status: "idle",
      parser_config: { adapter: "generic_table" },
    }),
    "insert club_schedule_sources"
  );
}

async function ensureAffiliation(sb, clubPlayerId, teamId, seasonLabel, apply, log) {
  if (!clubPlayerId || !teamId) {
    log(`affiliation skip (missing IDs)`);
    return;
  }
  const rows = unwrap(
    await sb
      .from("club_player_affiliations")
      .select("id")
      .eq("club_player_id", clubPlayerId)
      .eq("club_team_id", teamId)
      .eq("active", true),
    "query club_player_affiliations"
  );
  if (rows.length > 0) {
    log(`affiliation exists`);
    return;
  }
  log(`affiliation insert`);
  if (!apply) return;
  unwrap(
    await sb.from("club_player_affiliations").insert({
      club_player_id: clubPlayerId,
      club_team_id: teamId,
      season_label: seasonLabel,
      active: true,
    }),
    "insert club_player_affiliations"
  );
}

async function main() {
  const { apply, allowProd } = parseArgs();
  const url = process.env.SHOTS_SUPABASE_URL;
  const anonKey = process.env.SHOTS_SUPABASE_ANON_KEY;

  if (!url || !anonKey) {
    console.error("Error: SHOTS_SUPABASE_URL and SHOTS_SUPABASE_ANON_KEY are required.");
    process.exit(1);
  }

  const isProd = url.includes(PROD_REF);
  if (isProd && !allowProd) {
    console.error("Error: This would write to PROD. Pass --allow-prod to proceed.");
    process.exit(1);
  }

  const mode = apply ? "APPLY" : "DRY-RUN";
  const env = isProd ? "PROD" : "DEV";
  console.log(`\n${mode} on ${env}\n`);

  const sb = await connect(url, anonKey);
  const log = (msg) => console.log(`  ${msg}`);

  console.log(`\n--- Tracked returning players (${TRACKED_PLAYERS.length}) ---`);
  for (const player of TRACKED_PLAYERS) {
    console.log(`\nTracking: ${player.name}`);
    // Prefer existing shot-tracker row; do not invent HS players for Fresh/Soph here.
    const hsRows = unwrap(
      await sb.from("players").select("id, name, short_name").eq("name", player.name),
      `query players for ${player.name}`
    );
    const hsPlayerId = hsRows[0]?.id || null;
    if (!hsPlayerId) {
      log(`HS player missing (skip create): ${player.name}`);
    } else {
      log(`HS player exists: ${player.name}`);
    }
    const clubPlayerId = await ensureClubPlayer(sb, player.name, player.shortName, apply, log);
    await linkPlayers(sb, hsPlayerId, clubPlayerId, apply, log);
  }

  console.log(`\n--- Known club schedules (${PLAYERS.length}) ---`);
  for (const player of PLAYERS) {
    console.log(`\nScheduling: ${player.name}`);

    const hsRows = unwrap(
      await sb.from("players").select("id").eq("name", player.name),
      `query players for ${player.name}`
    );
    const hsPlayerId = hsRows[0]?.id || null;
    const clubPlayerId = await ensureClubPlayer(sb, player.name, player.shortName, apply, log);
    await linkPlayers(sb, hsPlayerId, clubPlayerId, apply, log);

    const teamId = await ensureClubTeam(sb, player.clubTeam, apply, log);
    const competitionId = await ensureCompetition(sb, player.competition, apply, log);
    const teamCompetitionId = await ensureTeamCompetition(sb, teamId, competitionId, apply, log);

    await ensureScheduleSource(sb, teamCompetitionId, player.scheduleUrl, apply, log);
    await ensureAffiliation(sb, clubPlayerId, teamId, player.seasonLabel, apply, log);
  }

  console.log(apply ? "\n✓ Complete\n" : "\n✓ Dry-run complete. Add --apply to write.\n");
}

main().catch((err) => {
  console.error(`\nError: ${err.message}\n`);
  process.exit(1);
});

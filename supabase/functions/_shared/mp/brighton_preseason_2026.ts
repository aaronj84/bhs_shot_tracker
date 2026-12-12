/**
 * Brighton's 2026 Fall preseason (non-region) slate from supabase/2026-varsity-schedule.csv
 * + MaxPreps scores in the season graph.
 *
 * Used as the rating-impact baseline when judging a proposed 2027 non-region slate.
 */
export const BRIGHTON_PRESEASON_2026_META = {
  season: "2026 Fall",
  label: "2026 preseason",
  game_type: "preseason",
  n: 5,
} as const;

/** Actual Brighton results (Brighton goals − opponent goals). */
export const BRIGHTON_PRESEASON_2026: Array<{
  date: string;
  opponent: string;
  goals_for: number;
  goals_against: number;
}> = [
  { date: "2026-08-05", opponent: "Orem", goals_for: 5, goals_against: 0 },
  { date: "2026-08-07", opponent: "Cedar", goals_for: 2, goals_against: 0 },
  { date: "2026-08-11", opponent: "Hillcrest", goals_for: 7, goals_against: 0 },
  { date: "2026-08-13", opponent: "Cyprus", goals_for: 8, goals_against: 0 },
  { date: "2026-08-17", opponent: "Morgan", goals_for: 6, goals_against: 0 },
];

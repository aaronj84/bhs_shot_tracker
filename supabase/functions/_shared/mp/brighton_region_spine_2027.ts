/**
 * Fixed 2027 Draft Region 5 spine for non-region slate what-ifs.
 *
 * Matches the E02b primary framing used for Pass 1 / codes:
 * 10 region games, 8–2, losses to Olympus + Alta at −1, other wins at +2.
 *
 * Slate impact = (region + proposed NR) − region-only, on a graph where
 * Brighton's real games are replaced by this spine.
 */
export const BRIGHTON_REGION_SPINE_2027_META = {
  season: "2027 Draft",
  label: "2027 Region 5 (8–2)",
  region: "Region 5",
  opponents: ["Alta", "Hillcrest", "Olympus", "Park City", "Skyline"],
  games_each: 2,
  record: { wins: 8, losses: 2 },
  win_margin: 2,
  loss_margin: -1,
  losses_to: ["Olympus", "Alta"],
  note: "E02b framing: +2 wins, −1 losses vs Olympus + Alta. Locked so 2026 vs 2027 NR slates share one spine.",
} as const;

/**
 * Ten stipulated Brighton margins (Brighton − opponent).
 * Two games vs each Draft Region 5 opponent.
 */
export const BRIGHTON_REGION_SPINE_2027: Array<{
  opponent: string;
  margin: number;
  date: string;
}> = [
  { date: "2027-09-01", opponent: "Alta", margin: 2 },
  { date: "2027-09-08", opponent: "Alta", margin: -1 },
  { date: "2027-09-02", opponent: "Hillcrest", margin: 2 },
  { date: "2027-09-09", opponent: "Hillcrest", margin: 2 },
  { date: "2027-09-03", opponent: "Olympus", margin: 2 },
  { date: "2027-09-10", opponent: "Olympus", margin: -1 },
  { date: "2027-09-04", opponent: "Park City", margin: 2 },
  { date: "2027-09-11", opponent: "Park City", margin: 2 },
  { date: "2027-09-05", opponent: "Skyline", margin: 2 },
  { date: "2027-09-12", opponent: "Skyline", margin: 2 },
];

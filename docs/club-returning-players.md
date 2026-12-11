# Brighton Club Assignment Tracking List (2027)

**Status:** Hold the database seed. First fill the Google Sheet `BHS - 2027 - Club - Player Assignments` with club info for this list. Come back to `supabase/seed_ari_sam_club_schedules.sql` and the schedule script after that sheet is updated. The cloud-agent notes name the file and columns; they do not include a live Sheet URL.

Players to track in `BHS - 2027 - Club - Player Assignments`.

**Source:** [2026 Team Rosters](https://docs.google.com/document/d/1cRHroHnaY4Vl9zUahX8Ny5pQXv6qOzmSLXGUGjrXIn4/edit?usp=drivesdk) (JV & Varsity, Fresh/Soph Blue, Fresh/Soph Orange).

## Exclusion rule

Excluded **Class of 2027** (seniors on the 2026 HS roster). No Class of 2026 players appear on that roster. Club visitation tracks players who can still return to Brighton; Class of 2027 graduates after the 2026 season.

## Included — Varsity / JV (Class of 2028–2030)

Names match `public.players` where the shot tracker already has them.

| Player | Short | Class | Squad (2026) |
| --- | --- | --- | --- |
| Abigail Platz | Abby | 2029 | Varsity |
| Abigail Tait | | 2028 | JV |
| Alegra Frye | | 2028 | JV |
| Ariana Mlikota | Ari | 2028 | Varsity |
| Audrey Curry | | 2028 | JV |
| Avery Christensen | | 2028 | JV |
| Caroline Sadler | | 2029 | JV |
| Charlotte McKinney | Charli | 2028 | JV |
| Finley Thomas | Finley | 2028 | Varsity |
| Grace Slagle | Grace | 2028 | Varsity |
| Hadlee Winegar | | 2029 | JV |
| Jane Erickson | | 2029 | JV |
| Jane Thackeray | Jane | 2029 | Varsity |
| Jaqueline Scott | Jackie | 2028 | Varsity (roster: Jacque Scott) |
| Jocelyn Waddoups | | 2028 | JV |
| Lyla Thomas | Lyla | 2029 | JV |
| Michi Matsumori | | 2029 | JV |
| Olivia West | | 2029 | JV |
| Paisley Beckstead | | 2028 | JV |
| Ruby Beckstead | | 2030 | JV |
| Samantha Wood | Sam | 2029 | JV |
| Savanna Zenger | Savvy | 2028 | Varsity |
| Sierra Smith | | 2029 | JV |
| Sophi Samani | | 2029 | JV |
| Susie Soffe | | 2029 | JV |
| Svea Johnson | | 2028 | JV |

**Count:** 26

## Included — Fresh/Soph Blue (Class of 2029–2030)

| Player | Class |
| --- | --- |
| Alanna Larsen | 2029 |
| Beth Anderson | 2029 |
| Brynley Gonzales | 2030 |
| Ellie Durham | 2030 |
| Emmeline Nielsen | 2030 |
| Kali-Shea Rogers | 2030 |
| Lily Pohlman | 2030 |
| Lizzie Fawson | 2029 |
| Lucy Ingebrigtsen | 2030 |
| Makenna Karr | 2030 |
| Mehana Larson | 2030 |
| Moira Murphey | 2029 |
| Myken Menlove | 2030 |
| Samantha Smith | 2029 |
| Sarah Fowles | 2030 |
| Skye Clark | 2029 |
| Sophie Adams | 2029 |

**Count:** 17

## Included — Fresh/Soph Orange (Class of 2029–2030)

| Player | Class |
| --- | --- |
| Alex Simmons | 2029 |
| Avery Tait | 2030 |
| Charlotte Williams | 2030 |
| Claire Liddell | 2030 |
| Claire Wood | 2029 |
| Emily Bryner | 2030 |
| Felicity Selander | 2030 |
| Izzy Garff | 2030 |
| Katie Jensen | 2030 |
| Lainey Heaton | 2030 |
| Lilyaina Moore | 2029 |
| Macy Brush | 2029 |
| Penny Clegg | 2029 |
| Reagan Dunn | 2030 |
| RJ Frank | 2030 |
| Summer Black | 2030 |
| Vienna Holtby | 2029 |
| Zoey Henderson | 2029 |

**Count:** 18

**Total tracked:** 61

## Excluded — Class of 2027 (seniors)

| Player | Short | Squad (2026) |
| --- | --- | --- |
| Addison Despain | Addison | Varsity |
| Charlotte Jacobsen | Sharky | Varsity |
| Georgia Mikell | Georgia | Varsity |
| Kailee Deeds | Kailee | Varsity |
| Kate Coccimiglio | Kate | Varsity |
| Lilah Sligting | | Varsity |
| Madeline Nate | Maddie | Varsity (roster: Maddy Nate) |
| Natalia Shepherd | Natalia | Varsity |
| Saige Thurgood | Saige | Varsity |
| Shai Farrer | Shai | Varsity |
| Stella Bollinger | Stella | Varsity |
| Tae Hansen | Tae | Varsity |

**Count:** 12

## Known club assignments (seeded)

| Player (shot-tracker name) | Club team | Schedule |
| --- | --- | --- |
| Ariana Mlikota | Avalanche ECNL G2009/10 | ECNL Northwest Girls U17 |
| Samantha Wood | La Roca FC ECNL G2010/11 | ECNL Northwest Girls U16 |
| Lyla Thomas | La Roca DPL | GotSport team schedule |

## Template

Use [`club-player-assignments-template.csv`](club-player-assignments-template.csv) as the starting Google Sheet body. Fill empty club columns as assignments are confirmed. Player names must match shot-tracker `players.name` when linking.

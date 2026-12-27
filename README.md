# Nature-Solo-Bot
Nature board game Solo mode automa

See [FEEDING_PHASE_FLOWCHART.md](./FEEDING_PHASE_FLOWCHART.md) for separate core Nature and Bamboo Grove feeding diagrams, including feeding priorities, trait triggers, hunting, and starvation.

## Disclaimer

This is an unofficial, fan-created software project that simulates the solo variant of Nature through bot-vs-bot gameplay for automated simulations and experimentation.

This project is not affiliated with, endorsed by, or sponsored by NorthStar Game Studio.

All trademarks and other intellectual property belonging to their respective owners remain their property. The game's original design and any third-party materials included in this repository are not claimed as my own.

The software is intended for research, experimentation, and automated simulation. It does not provide a human-playable version of the game.

For questions concerning the original game, please consult its official publisher.

## Running game experiments

To configure a batch with a desktop window, run:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m src.nature_solo_bot.cli.game_setup_ui
```

Select the game count and difficulty, then choose any modules and their Promo
cards. Nature Promo cards can be enabled separately. Use **Browse...** to
choose the folder where game logs will be saved; the default is `output\Nature`.
Each run creates a subfolder named
`Simulation_<module trigrams>_diff<difficulty>_<number>` there, then saves game
logs numbered in order under its `simulations` subfolder. Module trigrams use
the first two letters of the first word and the first letter of the next word
(for example, `bamboo_grove` becomes `BAG`); core-only runs use `NAT`.
Difficulty numbers range from 1 (easiest) to 5 (hardest), and the final number
increments independently for each module-and-difficulty combination. A
`run_settings.md` file beside the `simulations` subfolder records the run
configuration. The last chosen output folder is remembered for the next launch.

The **Analysis** tab defaults to the most recently updated simulation run. You
can also select a run folder (or its `simulations` subfolder), choose which
reports to generate, and save Google Sheets-compatible XLSX reports under
that run's `analysis` subfolder. Each workbook includes the run's trigram and
difficulty code in its title and a filter across all report columns. Numeric
values display at most three decimal places; the decimal separator follows the
spreadsheet locale (choose a comma-decimal locale for comma separators).

Run this command from the repository root to simulate 1,000 games with the
medium difficulty and no Promo cards. It writes one detailed `.log` file per
game in the `output` directory, including the seed, settings, phase actions,
trait triggers, round scores, and winner:

```powershell
.\.venv\Scripts\python.exe -m src.nature_solo_bot.cli.run_experiments
```

You can change the run settings and output directory with options:

```powershell
.\.venv\Scripts\python.exe -m src.nature_solo_bot.cli.run_experiments --games 1000 --start-seed 1 --difficulty hard --nature-promo --output-dir output
```

Use `--module-promo` to include Promo cards for selected modules, for example:

```powershell
.\.venv\Scripts\python.exe -m src.nature_solo_bot.cli.run_experiments --games 1000 --module bamboo_grove --module-promo bamboo_grove
```

Select one or more game modules with `--module`. The currently supported
module is `bamboo_grove`; module runs are saved in a module-specific output
subdirectory by default:

```powershell
.\.venv\Scripts\python.exe -m src.nature_solo_bot.cli.run_experiments --games 1000 --module bamboo_grove
```

Available difficulties are `easiest`, `easy`, `medium`, `hard`, and `hardest`.
Log files are named `gamelog_{difficulty_id}_difficulty_{unique_id}.log`
(difficulty IDs 0-4 in the order listed above). Each log also records the
game number, unique ID, seed, and settings. For use from Python code,
`BatchRunner` is available from `src.nature_solo_bot.experiments`.

## Analyzing trait assignments

Count how many times each trait was assigned by the winner and loser across
all logs in a folder (including subfolders). Assignments from tied games are
reported separately:

```powershell
.\.venv\Scripts\python.exe -m src.nature_solo_bot.cli.analyze_traits output\core\hardest
```

Add `--output output\core\hardest\trait_assignment_counts.xlsx` to save the
summary as a spreadsheet. Only successful trait assignments during adaptation are
counted; a trait appearing on a species board or triggering during feeding
does not count as a new assignment.
Game logs also record Bamboo Grove deck/discard counts, bamboo in the watering
hole, Bamboo Grove card origins, and bamboo scoring outcomes.

To see, for every trait and round, how many species carried it and how much
food those species ate on average, add `--food-by-trait`:

```powershell
.\.venv\Scripts\python.exe -m src.nature_solo_bot.cli.analyze_traits output\core\hardest --food-by-trait --output output\core\hardest\trait_food_by_round.xlsx
```

A species qualifies once per trait per round even if it has multiple copies.
The trait is read from the post-adaptation board, and food includes both plant
and meat food as well as bamboo eaten during that round. The report breaks
food totals down by type. Qualifying species that ate no food remain in the
average as zero-food observations.

To aggregate exact trait combinations instead, run:

```powershell
.\.venv\Scripts\python.exe -m src.nature_solo_bot.cli.analyze_traits output\core\hardest --trait-combinations --output output\core\hardest\trait_combinations.xlsx
```

Each species-round with at least one trait contributes one observation for its
exact trait combination, so the presence count is species-round appearances,
not unique game-rounds. Duplicate copies are preserved (for example,
`Fast + Fast` differs from `Fast`). The spreadsheet reports species-round appearances,
extinctions during feeding, total food scored by type, average food scored per
species-round, starting population at the start of feeding, and population
lost by the end of feeding. Extinct species count as losing their full
starting population. Species with no traits are included under `No traits`.
Game logs also report how many Avid Forager cards were present in the Nature
deck, including the setup food card, to make Promo deck contents easy to
verify.
The trait-combination report and its drop-one comparisons, removed-trait
averages, and pair averages are saved as separate sheets in the same
`trait_combinations.xlsx` workbook. The desktop Analysis tab does the same
whenever **Trait combinations** is selected.

To aggregate the same metrics by Solo species card instead of by trait
combination, run:

```powershell
.\.venv\Scripts\python.exe -m src.nature_solo_bot.cli.analyze_traits output\core\hardest --solo-species --output output\core\hardest\solo_species_stats.xlsx
```

Every species-round contributes one observation to its Solo species card's
totals. The report includes its number of species-round appearances,
extinctions during feeding, total food scored by type, average food scored per
species-round, starting population, and population lost by the end of feeding.

To compare game stats by outcome (winning, losing, or tied player), run:

```powershell
.\.venv\Scripts\python.exe -m src.nature_solo_bot.cli.analyze_traits output\core\hardest --winner-loser --output output\core\hardest\player_position_stats.xlsx
```

The columns aggregate stats for winning, losing, and tied players. The first
two rows count how often each occupied the initial first or second position.
Remaining rows report scored food totals and plant/meat breakdowns, population
given and lost, and species extinction rate. The most-played trait counts each
copy present on each species at the end of adaptation once per round.
Elephant Graveyard food and Bamboo scored rows are included when those modules
appear in the logs. The desktop report selection also offers this comparison.

To compare trait and exact-combination performance, run:

```powershell
.\.\.venv\Scripts\python.exe -m src.nature_solo_bot.cli.analyze_traits output\core\hardest --trait-performance --output output\core\hardest\trait_performance.xlsx
```

The spreadsheet includes win rate, final score margin, extinction rate, and food
scored per starting population for individual traits and exact combinations.
Win/loss/tie and score-margin observations count each player-game once when a
trait or combination appears on that player's post-adaptation board in round
one. Feeding and survival metrics aggregate species-rounds across the whole
game. The spreadsheet reports both sample units separately; win-rate is calculated
over decisive exposed player-games, excluding ties, and is blank when there
are no decisive samples. These are associations, not controlled estimates of
a trait's causal effect. The desktop Analysis tab also offers **Trait
performance**.

To run the drop-one comparison directly on an existing combinations spreadsheet
without re-parsing game logs, run:

```powershell
.\.venv\Scripts\python.exe -m src.nature_solo_bot.cli.compare_trait_combinations output\core\hardest\analysis\trait_combinations.xlsx
```

This command adds the comparison, removed-trait averages, and pair-averages
sheets to the input workbook by default. For a CSV input, it creates one
workbook containing the original report and those three sheets. `--output`
selects a different combined workbook. The detailed report writes one row per
distinct one-trait removal. For example,
`Fast + Fast + Social` is compared with `Fast + Social` and `Fast + Fast`;
duplicate copies that produce the same subset are compared only once. It
reports the difference in average food per species-round, extinction rate,
and food per starting population, with both sample counts. Differences are
the full combination's value minus the smaller combination's value. If a
smaller combination is absent from the input CSV, its comparison row is
marked `subset_missing` and its metrics are left blank. This uses aggregated
spreadsheet statistics, so the comparisons are descriptive and do not control for
Solo species, round, or other game conditions.

The removed-trait averages file has one row per removed trait, with comparison
counts and the unweighted means of food-per-round, extinction-rate, and
food-per-population differences. Blank comparison values are skipped.

The pair averages file has one row for each observed two-trait subset,
including repeated traits such as `Fast + Fast`. It averages the same three
difference metrics over the larger combinations that become that pair when
one trait is removed. Its `comparison_count` is the number of such observed
comparisons; pairs without a larger combination in the input are omitted.

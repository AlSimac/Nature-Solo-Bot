# Feeding Phase Flowcharts

The diagrams below document the solo engine's feeding behavior for Nature with Spring. It includes Spring egg population growth, egg feeding, phase flow, candidate order, forage resolution, and hunt/prey selection.

## Nature

### Mini-modules

Spring adds eggs to the watering hole whenever a card is discarded to refill plant or bamboo food. Eggs are tracked separately for Rani and the player, and only an Opportunistic forager can eat one.

### Phase and turn flow

```mermaid
flowchart TD
    A["Enter feeding phase"] --> B["Set current phase to FEEDING"]
    B --> C{"Any hungry species and any player not passing?"}
    C -- No --> Z["Leave feeding phase; proceed to scoring"]
    C -- Yes --> D["Visit players in order, starting at first_player_index and wrapping"]
    D --> E{"Has this player already passed?"}
    E -- Yes --> G["Continue to next player"]
    E -- No --> H{"Does this player have a hungry species?"}
    H -- No --> I["Mark player as passing"]
    I --> G
    H -- Yes --> J{"Owned egg present and no hungry Opportunistic species?"}
    J -- Yes --> J1["Discard one owned egg and add 1 population"]
    J1 --> J2{"Any species with Opportunistic?"}
    J2 -- Yes --> J3["Use the oldest Opportunistic species"]
    J2 -- No --> J4["Use the oldest species"]
    J3 --> K
    J4 --> K
    J -- No --> K["Build feeding candidate order"]
    K --> EE{"Spring eggs are eligible for a hungry Opportunistic forager?"}
    EE -- No --> L["Try the normal candidate order"]
    EE -- Yes --> EF{"Opponent egg present, or no plant food and owned egg present?"}
    EF -- Yes --> EG["Eat 1 egg"]
    EG --> EH["Remove opponent eggs first, then owned eggs"]
    EH --> EI["Resolve post-forage triggers"]
    EI --> G
    EF -- No --> L
    L --> M{"Any untried candidate species?"}
    M -- Yes --> N{"Is candidate a hunter?"}
    N -- No --> O{"Available plant food estimate > 0?"}
    O -- No --> M
    O -- Yes --> P["Try one forage, refilling watering hole if needed"]
    P --> Q{"Forage succeeded?"}
    Q -- No --> M
    Q -- Yes --> R["Resolve post-forage triggers and Avid Forager bonus forages"]
    R --> G
    N -- Yes --> S["Try to hunt a valid prey"]
    S --> T{"Hunt succeeded?"}
    T -- No --> M
    T -- Yes --> U["Resolve prey death, Horned losses, then all Scavenging triggers"]
    U --> V["Resolve Opportunistic triggers if plants remain"]
    V --> G
    M -- No --> W["Starve the highest-priority hungry species by killing one population"]
    W --> G
    G --> X{"End of player rotation?"}
    X -- No --> E
    X -- Yes --> C
```

### Spring egg resolution

```mermaid
flowchart TD
    A["Begin active player's feeding turn"] --> B{"Owned egg present?"}
    B -- No --> Z["Continue with normal candidate feeding"]
    B -- Yes --> C{"Any hungry species with Opportunistic?"}
    C -- Yes --> Z
    C -- No --> D["Discard one owned egg"]
    D --> E{"Any species with Opportunistic?"}
    E -- Yes --> F["Choose the oldest Opportunistic species"]
    E -- No --> G["Choose the oldest species"]
    F --> H["Add 1 population"]
    G --> H

    I["Candidate order is ready"] --> J{"First hungry non-hunter with Opportunistic?"}
    J -- No --> Z
    J -- Yes --> K{"Opponent egg present?"}
    K -- Yes --> L["Eat 1 egg before plant food"]
    K -- No --> M{"Plant food available?"}
    M -- Yes --> Z
    M -- No --> N{"Owned egg present?"}
    N -- Yes --> L
    N -- No --> Z
    L --> O["Remove opponent egg first, then owned egg"]
    O --> P["Resolve post-forage triggers"]
```

### Feeding candidate order

```mermaid
flowchart TD
    A["Collect this player's hungry species"] --> B["Separate foragers and hunters"]
    B --> C["Rank foragers by projected total food gain, highest first"]
    C --> D["Keep original species order for ties"]
    D --> E["Append hungry hunters in original species order"]
    E --> F["Before ordinary candidates, try eligible Opportunistic foragers for eggs"]
    F --> G["Try remaining candidates in order; take the first successful action"]
```

### Forage and plant-food resolution

```mermaid
flowchart TD
    A["Begin initial forage"] --> B["Estimate amount: size + 2 per Clawed + 2 per Social"]
    B --> C["Cap by hungry population and available plant-food estimate"]
    C --> D{"Watering hole has enough plants for estimate?"}
    D -- No, hand has cards --> E["Discard a random card; add its printed food value as plants"]
    E --> F["With Spring, add 1 egg belonging to the active player"]
    F --> B
    D -- Yes --> G{"Any plant remains in watering hole?"}
    D -- No, hand empty --> G
    G -- No --> H["Initial forage fails; try next candidate"]
    G -- Yes --> I["Eat plants, capped by hunger and plants present"]
    I --> J{"Did this remove the last plant?"}
    J -- Yes --> K["Every Tusked copy in the game triggers: eat 1 meat each"]
    J -- No --> L{"Plants remain in watering hole?"}
    K --> L
    L -- Yes --> M["Active player's Opportunistic copies trigger: eat 2 meat each"]
    L -- No --> N{"More Avid Forager copies to attempt?"}
    M --> N
    N -- No --> O["Finish feeding turn"]
    N -- Yes --> P["Attempt bonus forage using the same refill and eating rules"]
    P --> Q{"Bonus forage succeeded?"}
    Q -- No --> O
    Q -- Yes --> R{"Did this remove the last plant?"}
    R -- Yes --> K
    R -- No --> L
```

### Hunt and prey selection

```mermaid
flowchart TD
    A["Try a hungry hunter"] --> B["Inspect next species as a possible prey"]
    B --> C{"Any species left to inspect?"}
    C -- No --> D{"Any valid prey found?"}
    C -- Yes --> E{"Not the hunter itself, defense <= attack, and prey Fast copies <= hunter Fast copies?"}
    E -- Yes --> F["Add species to valid prey"]
    E -- No --> B
    F --> B
    D -- No --> G["Hunt fails; try next candidate"]
    D -- Yes --> H["Rank targets by hunter's expected population losses"]
    H --> I["Minimize own prey killed + hunter losses from prey's Horned copies"]
    I --> J["Tie-break: opponent prey, smaller size, older species"]
    J --> K["Hunter eats meat equal to prey size, capped by hunger"]
    K --> L["Kill one prey population"]
    L --> M["If prey had Horned, kill up to prey size per Horned copy from hunter"]
    M --> N["Every Scavenging copy on every species triggers: eat 2 meat each"]
    N --> O{"Plants remain in watering hole?"}
    O -- Yes --> P["Active player's Opportunistic copies trigger: eat 2 meat each"]
    O -- No --> Q["Finish feeding turn"]
    P --> Q
```

Foragers are ordered once at the start of the player's turn by projected total food gain, with original species order breaking ties; hunters follow in species order. Spring egg feeding is checked before this normal candidate loop and is not rebuilt or reordered by refilling.

At the start of a feeding turn, if the player has an owned egg and no hungry Opportunistic species, the player discards that egg and adds one population. The population is placed on the oldest Opportunistic species if available, otherwise the oldest species. This can happen once for the turn as implemented by the engine's start-of-turn check.

An eligible hungry Opportunistic forager eats 1 egg before ordinary candidates. Opponent eggs are always eligible before plant food. If the opponent has no eggs, owned eggs are eligible only when there is no plant food in the watering hole. Egg removal takes opponent eggs first and then owned eggs, up to 1 egg per egg-feeding action. After an egg is eaten, normal post-forage triggers resolve and that feeding turn ends.

Whenever a card is discarded to refill the watering hole, Spring adds 1 egg for the active player in addition to the card's printed plant or bamboo food. Refilling a plant-foraging action can create or replenish plant food and an owned egg while the candidate order remains fixed.

The forage amount is capped by hunger and available plants. Clawed adds two plants per copy and Social adds two food from the source per copy. Tusked triggers for every species belonging to either player, once per copy, when the last plant leaves the watering hole. Refilling can empty the watering hole again later in the round.

Attack and defense start at species size. Clawed adds two attack and one defense per copy; Opportunistic adds one defense; Plated adds four defense; Tusked adds two defense. Each Horned copy causes hunter losses equal to prey size, capped by the hunter's current population. These losses are included in prey ranking and applied after the prey is killed.

When no candidate can feed, one population is killed from the first available group:

1. Hungry hunters, in species order.
2. Foragers with no food at all, lowest population first and then oldest first.
3. Other hungry foragers, in species order.

The same population-loss and extinction handling used for a hunt applies. Feeding ends once no species is hungry, or the engine's turn loop has no non-passing players left. Scoring counts each Spring egg left in species as 1 point, clears eaten food from species, and applies end-of-round population-loss effects.

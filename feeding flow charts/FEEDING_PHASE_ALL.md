# Feeding Phase Flowcharts

The diagrams below document the solo engine's feeding behavior for games of Nature with every mini-modules. It includes phase flow, candidate order, forage resolution, and hunt/prey selection.

## Nature 

### Mini-modules

Elephant Graveyard is a mini-module that can be used with Nature. Its population-loss trigger and Scavenging rules are shown in the dedicated flow below.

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
    H -- Yes --> J["Build feeding candidate order"]
    J --> K{"Any untried candidate species?"}
    K -- Yes --> L{"Is candidate a hunter?"}
    L -- No --> M{"Available plant food estimate > 0?"}
    M -- No --> K
    M -- Yes --> N["Try one forage, refilling watering hole if needed"]
    N --> O{"Forage succeeded?"}
    O -- No --> K
    O -- Yes --> P["Resolve post-forage triggers and Avid Forager bonus forages"]
    P --> G
    L -- Yes --> R["Try to hunt a valid prey"]
    R --> S{"Hunt succeeded?"}
    S -- No --> K
    S -- Yes --> T["Resolve prey death and Horned losses, then all Scavenging triggers: 2 meat per copy normally; 1 with Elephant Graveyard"]
    T --> U["Resolve Opportunistic triggers if plants remain"]
    U --> G
    K -- No --> X{"Elephant Graveyard enabled, has meat, and active player has a hungry Scavenging species?"}
    X -- Yes --> Y["First hungry Scavenging species eats 1 meat from the graveyard"]
    X -- No --> V["Starve the highest-priority hungry species by killing one population"]
    Y --> G
    V --> G
    G --> W{"End of player rotation?"}
    W -- No --> E
    W -- Yes --> C
```

### Feeding candidate order

```mermaid
flowchart TD
    A["Collect this player's hungry species"] --> B["Separate foragers and hunters"]
    B --> C["Rank foragers by projected total food gain, highest first"]
    C --> D["Keep original species order for ties"]
    D --> E["Append hungry hunters in original species order"]
    E --> F["Try candidates in order; take the first successful action"]
```

### Forage and plant-food resolution

```mermaid
flowchart TD
    A["Begin initial forage"] --> B["Estimate amount: size + 2 per Clawed + 2 per Social"]
    B --> C["Cap by hungry population and available plant-food estimate"]
    C --> D{"Watering hole has enough plants for estimate?"}
    D -- No, hand has cards --> E["Discard a random card; add its printed food value as plants"]
    E --> B
    D -- Yes --> F{"Any plant remains in watering hole?"}
    D -- No, hand empty --> F
    F -- No --> G["Initial forage fails; try next candidate"]
    F -- Yes --> H["Eat plants, capped by hunger and plants present"]
    H --> I{"Did this remove the last plant?"}
    I -- Yes --> J["Every Tusked copy in the game triggers: eat 1 meat each"]
    I -- No --> K{"Plants remain in watering hole?"}
    J --> K
    K -- Yes --> Q["Active player's Opportunistic copies trigger: eat 2 meat each"]
    K -- No --> L{"More Avid Forager copies to attempt?"}
    Q --> L
    L -- No --> R["Finish feeding turn"]
    L -- Yes --> N["Attempt bonus forage using the same refill and eating rules"]
    N --> O{"Bonus forage succeeded?"}
    O -- No --> R
    O -- Yes --> P{"Did this remove the last plant?"}
    P -- Yes --> J
    P -- No --> K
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
    M --> N["Every Scavenging copy on every species triggers: eat 2 meat normally, or 1 with Elephant Graveyard"]
    N --> O{"Plants remain in watering hole?"}
    O -- Yes --> P["Active player's Opportunistic copies trigger: eat 2 meat each"]
    O -- No --> Q["Finish feeding turn"]
    P --> Q
```

### Elephant Graveyard mini-module

```mermaid
flowchart TD
    A["A population is killed for any reason"] --> B["Add 1 meat to the Elephant Graveyard"]
    C["A hunt succeeds"] --> D["Every Scavenging copy on every species triggers"]
    D --> E{"Elephant Graveyard enabled?"}
    E -- No --> F["Each copy feeds 2 meat to its species"]
    E -- Yes --> G["Each copy feeds 1 meat to its species"]
    H["All normal feeding candidates fail"] --> I{"Graveyard has meat and active player has a hungry Scavenging species?"}
    I -- No --> J["Use normal starvation priority"]
    I -- Yes --> K["First hungry Scavenging species eats 1 meat from the graveyard"]
    K --> L["Feeding action succeeds; continue the round"]
```

Foragers are ordered once at the start of the player's turn by projected total food gain, with original species order breaking ties; hunters follow in species order. Refilling does not rebuild that order or change the selected forager. Each successful forage resolves Opportunistic effects before the next Avid Forager attempt. Projections value each card in hand at three plants; an actual refill adds the discarded card's printed food value.

The forage amount is capped by hunger and available plants. Clawed adds two plants per copy and Social adds two food from the source per copy. Tusked triggers for every species belonging to either player, once per copy, when the last plant leaves the watering hole. Refilling can empty the watering hole again later in the round.

Attack and defense start at species size. Clawed adds two attack and one defense per copy; Opportunistic adds one defense; Plated adds four defense; Tusked adds two defense. Each Horned copy causes hunter losses equal to prey size, capped by the hunter's current population. These losses are included in prey ranking and applied after the prey is killed. With Elephant Graveyard enabled, every killed population adds one meat there, including deaths from hunts, Horned, starvation, and other causes. After all normal feeding candidates fail, the active player's first hungry Scavenging species may eat one graveyard meat as a separate feeding action; this happens before starvation.

When no normal feeding candidate can feed, Elephant Graveyard gets one last check before starvation: if enabled and stocked, the active player's first hungry Scavenging species eats one meat. Otherwise, one population is killed from the first available group:

1. Hungry hunters, in species order.
2. Foragers with no food at all, lowest population first and then oldest first.
3. Other hungry foragers, in species order.

The same population-loss and extinction handling used for a hunt applies. Feeding ends once no species is hungry, or the engine's turn loop has no non-passing players left. Scoring then counts remaining food, clears it from species, and applies end-of-round population-loss effects.
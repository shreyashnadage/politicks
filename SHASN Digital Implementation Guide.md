# **Technical Specification: SHASN Digital Implementation**

This document serves as the comprehensive logic and data manifest for developing a PC/mobile version of the board game **SHASN**.

## **1\. Game Initialization & Setup**

The engine must handle the following sequence to begin a match:

### **Player Config**

* **Capacity**: 2–4 Players.  
* **Selection**: Players choose a **Player Mat** (color/identity) and receive a bag of **Voter Pegs** of that color. In a digital environment, this should also initialize a PlayerState object tracking resources, ideology cards, and active powers.

### **Initial Resource Scaling**

To offset the "First Player Advantage," resources are distributed based on turn order. This is a critical balancing mechanic:

* **Determining Player 1**: All players vote for a starter. Players **cannot** vote for themselves. In the event of a tie, the digital engine must trigger a re-vote among the tied candidates.  
* **P1**: Starts with 1 resource of choice.  
* **P2**: Starts with 2 resources of choice.  
* **P3**: Starts with 3 resources of choice.  
* **P4**: Starts with 4 resources of choice.  
* **Implication**: The UI must provide a "Resource Picker" modal for each player during setup before the main board is interactable.

### **HQ Mat State**

* **Vote Bank Deck**: Shuffle and reveal the top 3 cards in the "Open" slots. These are the only cards players can "Influence" during their turn.  
* **Deck Initialization**: Initialize the **Ideology Deck**, **Conspiracy Deck**, and **Headline Deck**. If any deck is depleted, the discard pile must be reshuffled (except for cards held by players or placed on the board).

## **2\. Core Game Entities & State Tracking**

### **The Board & Zones**

* **Zone Schema**: Each zone has a fixed capacity (e.g., 9, 11, 17, or 21). Zones must be treated as nodes in a graph to facilitate adjacency checks.  
* **Majority Threshold**: Defined as floor(Total\_Capacity / 2\) \+ 1. For an 11-capacity zone, the threshold is 6\.  
* **Voter States**:  
  * **Normal**: Standard voter peg. Subject to movement and conversion.  
  * **Majority ('S' side)**: Once the threshold is hit, the engine "locks" the required number of pegs. These represent the player's secure base.  
  * **Volatile**: Permanent pegs in black-circle spaces. These trigger "Headlines" upon occupancy and are immune to almost all powers.  
* **Adjacency**: The engine must store a Map\<ZoneID, List\<ZoneID\>\> of shared boundaries. Gerrymandering is only valid between adjacent zones.

### **Resources**

* **Cap**: 12 resources total across all types.  
* **Overflow Logic**: At the start of the Main Actions phase, if Player.Resources.Total \> 12, the UI must force a "Discard" action before any other interaction is permitted.  
* **Types**:  
  * **Funds** (Capitalist): Typically used for purchasing influence.  
  * **Media** (Showman): Required for advanced conversions.  
  * **Clout** (Supremo): Used for aggressive resource snatching.  
  * **Trust** (Idealist): Essential for mass mobilization.

## **3\. Card Manifest & Content**

| Card Type | Metadata / Content | Logic & Function |
| :---- | :---- | :---- |
| **Ideology Card** | **Front/Back**: Policy Question. **Answers**: Option A vs Option B. **Payload**: Resource rewards & Ideology Type (Color). | **Dilemma Mechanic**: UI must hide rewards. Selecting an answer increments the player's IdeologyCount\[Type\]. These cards act as "XP" for unlocking powers. |
| **Vote Bank Card** | **Yield**: 1, 2, or 3 voters. **Cost**: Specific resource icons. **Marked Resource**: One icon has a unique border. | **Placement Rule**: Atomic placement. If a card yields 3 voters, all 3 must go to the same zone. You cannot split 1-2 across zones. |
| **Conspiracy Card** | **Abilities**: Block\!, Reverse\!, etc. **Cost**: 4 or 5 resources (any type). | **Stack Logic**: Digital engine must support a reactive stack. If Player A plays a card, Player B must have a "Reaction Window" to play a "Block\!" card. |
| **Headline Card** | **Type**: 70% Negative, 30% Positive. **Text**: Narrative interaction or penalties. | **Trigger**: Placed in a queue when a Volatile Zone is hit. Resolved during the Cleanup phase of the current player's turn. |

## **4\. Turn Flow Logic (Finite State Machine)**

1. **Phase: Dilemma**  
   * System selects top IdeologyCard.  
   * Active player chooses Answer A or B.  
   * State update: Player.IdeologyStack.Add(Card), Player.Resources.Add(Payload).  
2. **Phase: Passive Income**  
   * Trigger Player.CalculatePassives(). Grant 1 resource per 2 cards of the same ideology.  
   * *Example*: 4 Capitalist cards \= \+2 Funds per turn.  
   * Run ResourceCapCheck. If \>12, enter DiscardMode.  
3. **Phase: Main Actions (Asynchronous)**  
   * **Influence**: Spend resources to buy open Vote Bank cards.  
   * **Gerrymander**: Reposition 1 voter per owned majority.  
   * **Conspiracy**: Buy cards from the hidden deck or play held cards.  
   * **Negotiate**: Initiate a trade with another player. Both must accept via UI.  
   * **Diplomacy**: Form Coalitions (requires swapping highest-count ideology cards).  
4. **Phase: Cleanup**  
   * Process the HeadlineQueue.  
   * Refresh the HQ Mat (replace purchased Vote Bank cards).  
   * Reset "once-per-turn" flags and pass the turn index.

## **5\. Advanced Mechanics & Logic Constraints**

### **Majority & Scoring**

* **Capture Event**: When Current\_Voters \>= Majority\_Threshold:  
  * Trigger visual "Flip" animation.  
  * Flip precisely the threshold amount to the 'S' side.  
  * *Scenario*: If Player has 5 voters in an 11-zone and places a 3-voter bank, they reach 8\. Only 6 are flipped to 'S'. The remaining 2 stay as "Normal" (vulnerable).  
* **Points**: The score is the current count of 'S' side pegs. If a majority is "broken" (via Level 6 powers), the score decreases immediately.

### **Gerrymandering Rules**

* **Eligibility**: Only "Normal" (blank-side) voters can be moved.  
* **Power Scaling**: 1 move per turn, per **individual** (non-coalition) majority.  
* **Movement Logic**:  
  * Move from Majority Zone to Adjacent Zone.  
  * Move from Adjacent Zone into Majority Zone.  
  * Move between two Adjacent Zones sharing a border with the Majority Zone.

### **Coalition Diplomacy**

* **Formation**: Combined voters of Player A and B reach the threshold.  
* **Ideological Compromise**: This is the "tax" for alliances. Both players must swap their "strongest" ideology card.  
  * *System Logic*: Find max count in Player.IdeologyStack. Swap one card of that type.  
* **Drawbacks**: Coalitions do **not** grant Gerrymandering powers.  
* **Betrayal**: Withdrawal is instant. If Player A withdraws, and the remaining voters of Player B are below the threshold, the majority is lost.

### **Volatile Zones**

* Voters placed here are IsLocked \= true.  
* They trigger headlines for the player who *occupied* the space, regardless of whose turn it is (e.g., if Player A gerrymanders Player B's voter into a volatile spot, Player B triggers the headline).

## **6\. Ideologue Power Table**

| Level | The Capitalist (Green) | The Showman (Blue) | The Supremo (Red) | The Idealist (Yellow) |
| :---- | :---- | :---- | :---- | :---- |
| **Passive** | \+1 Funds per 2 cards. | \+1 Media per 2 cards. | \+1 Clout per 2 cards. | \+1 Trust per 2 cards. |
| **Lvl 4** | **Open Market**: Trade 1 resource for 2 from the reserve (Arbitrage). | **Echo Chamber**: \+1 voter per card influenced. Limited to 3/turn. | **Donations**: Snatch up to 2 resources total from rivals (no trade required). | **Blind Faith**: Ignore the "Marked" resource cost on up to 3 cards/turn. |
| **Lvl 6** | **Land Grab**: Remove 2 voters (any type) back to owner hand. High disruption. | **Targeted Marketing**: Spend (2 Media \+ 3 Any) to flip 2 enemy voters to your color. | **Civil Disobedience**: Spend 1 resource to delete 1 enemy voter (Max 2/turn). | **Mass Mobilisation**: Every Gerrymander action now moves 2 voters instead of 1\. |

*Note: Level 6 powers can target 'S' side majority voters, potentially causing a zone capture to revert or a coalition to fail.*

## **7\. End-Game Conditions**

### **Primary Trigger**

The game enters the FinalState when **every zone** on the board reaches a majority status. The player with the highest 'S' peg count is the winner.

### **The "Full Board" Clause (Stalemate Prevention)**

If the board reaches 100% occupancy before all majorities are formed:

1. Identify the player who triggered the final space occupancy.  
2. **Sudden Death Round**: Every other player gets exactly one final turn.  
3. **Space Constraints**: In this round, if a Vote Bank card is influenced, only the voters that "fit" in empty slots are placed. The remainder are discarded.  
4. After the last player finishes, the system compares 'S' peg counts.

## **8\. Digital UI/UX Requirements**

* **Fog of War**: The rewards for answering policy questions must be hidden to ensure players vote based on ideology (or intuition) rather than just optimization.  
* **Map Interaction**: When selecting a zone, show a "Majority Tracker" (e.g., 4/6 needed). Highlight valid zones for Gerrymandering based on owned majorities.  
* **Resource Tracker**: A prominent widget showing all 4 resource counts and the total cap status.  
* **Conspiracy Stack**: A clear visual indicator when a "Block\!" window is open for other players.  
* **History Log**: Log every stand taken. *Example*: "Player 1 took a Capitalist stand on Healthcare Privatization." This allows players to track the ideological evolution of their opponents.
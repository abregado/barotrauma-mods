# BehaviouralTalents: talent ideas

Working notes for the 1.15 rebuild. Direction so far: keep the mod's structure and its exclusive
"personality" picks, rebuild the trees on current vanilla, and give **each job its own personality
traits**. View the trees with `python tools/talent_viewer.py` (see README).

## How to read the ratings

Talents are XML only, so an idea works if it fits the game's existing triggers, conditions and
abilities. The building blocks below were checked against the 1.15.38.1 game files.

- **Easy**: maps onto existing building blocks, as described.
- **Approximate**: works if part of the idea is relaxed (usually "nearby" instead of an exact rule).
- **Override**: also needs an item to be overridden (the mod then touches more than talents, and
  conflicts with other mods that change that item).
- **Needs code**: UI, highlighting or rules the XML can't express. It would need a C#/Lua mod
  (a hard dependency for every player) or a redesign.

Useful building blocks found in the game files:

| Need | Building block |
|---|---|
| "inside / outside the sub" | `AbilityConditionInHull`, and the `InPlayerSubmarine` conditional on a character |
| "ally nearby / nobody nearby" | `AbilityConditionAllyNearby distance=…` (no "same room" check: distance is the stand-in) |
| a buff for the crew | `CharacterAbilityApplyStatusEffectsToAllies` + a talent affliction with `<StatValue>` (e.g. `SkillGainSpeed`) |
| "when I gain skill, someone else also does" | `OnGainSkillPoint` + `CharacterAbilityGainSimultaneousSkill` (what Trickle Down uses) |
| mission type | `AbilityConditionMission missiontype="…"` |
| treatment with an item | `OnApplyTreatment` + `AbilityConditionItem identifiers="…"` |
| give an item | `CharacterAbilityPutItem itemidentifier="…"` |
| extra loot | `OnLootCharacter` + `CharacterAbilityRegenerateLoot` |
| once per round / life | `maxtriggercount` on an ability group, or a marker affliction |
| repair bonuses | `OnRepairComplete`, `CharacterAbilityGiveItemStat`, `MaxRepairConditionMultiplierMechanical/Electrical` |
| alternate skill gain | `CharacterAbilityMultitasker` exists in the game but no vanilla talent uses it any more |

Not available: counting how many crew are wounded, "is dragging someone", sonar mode, submarine
speed, outlines or highlights, HUD readouts, wall health above 100%, and triggers on *other* players
touching an item.

## Assessment of the ideas so far

| Idea | Rating | Notes |
|---|---|---|
| **Eagle Eye** (Captain gains Weapons when gaining Helm) | Easy | `OnGainSkillPoint` + `AbilityConditionSkill` (helm) + `GainSimultaneousSkill skillidentifier="weapons"`. |
| **Live Human Testing** (alien blood on crew → genetic material, 1/round) | Easy | `OnApplyTreatment` + item `alienblood` → `PutItem`; limit with `maxtriggercount`/marker. Pick which genetic material (random needs a small trick). |
| **Red Cross** (Blood Donor replacement) | Easy (mostly) | Same pattern as above, plus a blood pack and a 3-per-round cap. "500% duration" depends on what alien blood actually applies: check the item. |
| **Max condition instead of repair speed** | Easy | Stats exist: `MaxRepairConditionMultiplierMechanical/Electrical`. The old mod already did this in Better Than New. |
| **Culling Protocol** (more loot from Nest kills when outside) | Easy | `OnLootCharacter` + `AbilityConditionMission missiontype="Nest"` + not in hull → `RegenerateLoot`. Triggers on *looting*, not on the kill. |
| **Multitasker** (Assistant: double skill if different from last) | Easy, needs testing | The game ships `CharacterAbilityMultitasker`, presumably for exactly this. Parameters unknown until tested. |
| **Angry Leader** (psychosis near others, +25% crew skill gain) | Approximate | "Same room" becomes "within N metres". Psychosis and the crew skill buff are simple. |
| **Alone with Myself** (alone on board → crew skill gain, you get psychosis) | Approximate | "Only one on board" becomes "no crewmate within N metres while you're in the sub". The crew buff goes to everyone (or only those outside, via `InPlayerSubmarine`). |
| **Pair Programming** (same repair together → double gain) | Approximate | Becomes: when you gain Electrical/Mechanical skill with an ally nearby, nearby allies also gain it. "Same task" can't be checked. |
| **Paramedic** (dragged crew lose vitality 75% slower) | Approximate | "Being dragged" becomes "unconscious crew within ~1 m of you". There's no vitality-decay stat, so it slows oxygen and blood loss instead. |
| **Suit Status** (outside: unconscious crew outside decay 50% slower) | Approximate | Same as Paramedic, filtered to characters not in the sub. |
| **Got him!** (crew morale after a kill beyond visible range) | Approximate | `OnCrewKillCharacter` works; "beyond visible range" becomes e.g. "killed while you're inside the sub" or "with a turret". |
| **Maintenance Inspection** (repaired items get an efficiency bonus) | Approximate | `OnRepairComplete` → item stat (engine/pump speed, battery capacity…). "For a certain time" is the hard part: bonuses likely last until round end. |
| **Unwilling Volunteer** (medical work on prisoners → more skill/XP) | Approximate, unsure | Treatment triggers are fine; *identifying a prisoner* is the unknown (handcuffed? escort-mission NPC?). Needs a test. |
| **Streber** (double medal bonus) | Override | Medals give XP from the medal item. The talent gives a marker affliction, and the medal item override checks it and gives XP again. |
| **My Favourite Part** | Approximate + needs code | See the breakdown below. |
| **Running Silent** (Helm gain with passive sonar at speed) | Needs code / Override | No conditions for sonar mode or sub speed. Only possible through a fragile navigation-terminal override. |
| **Not on my watch** (≥2 badly wounded → red highlight, hover status) | Needs code | Can't count wounded crew or draw highlights. A cut-down XML version could buff you when any crewmate is unconscious (`AbilityConditionCrewMemberUnconscious`). |
| **That wasn't us** (see enemies behind walls, tell sounds apart) | Needs code | Through-wall vision belongs to the thermal goggles item, not to talents. |
| **Combat reinforcement** (hull segments to 200%) | Needs code | Wall health can't go above max, and submarine upgrades are sub-wide. |

### My Favourite Part, piece by piece

> Choose one ship part. You repair it very fast; repairing it gives it a timed efficiency bonus; you
> see its state anywhere; when anyone else touches it you get Psychosis and the bonus is removed.

| Piece | Verdict | How |
|---|---|---|
| Choose a single part | Approximate | A ShowCase pick of a part **type** (Reactor, Engine, Oxygen Generator, Fabricator, Pumps…). Talents can't point at one item, but most subs have one reactor, one O₂ generator and one or two engines, so in practice it's "that part". |
| Efficiency bonus after repair | Easy | `OnRepairComplete` + `AbilityConditionItem tags="reactor"` → `CharacterAbilityGiveItemStat` (e.g. `ReactorMaxOutput`, `ReactorFuelConsumption`, `EngineMaxSpeed`, `PumpSpeed`, `FabricationSpeed`). Vanilla Pump'n'Dump does this for pumps. |
| …for a certain time | Approximate | Item stats have no timer, so the bonus lasts **for the round** (or longer with `save="true"`). Repeated repairs don't stack (the highest value wins). |
| Very fast repair of that part | Unsure | Repair speed is a character stat, not a per-item one, and there's no "while repairing X" condition. Options: a general repair bonus, or a free submarine upgrade for that part's category (`CharacterAbilityUpgradeSubmarine`). Needs testing. |
| See its state anywhere | Approximate | No talent HUD exists. Nearest: hand out a Handheld Status Monitor (`PutItem handheldstatusmonitor`), which shows the whole sub, not one part. |
| Others touching it → you get Psychosis | Needs code | Talents only react to your own actions. An item override could react to the *other* person, but can't reach you. |
| …and the bonus is removed | Needs code | Item stats can't be taken off from XML. |

The core loop (pick a part, keep it in top shape, it runs better) is easy. The jealousy is the
personality part and the hard part. XML-only ways to keep a downside:

1. **Flip the penalty onto the intruder** (item override): anyone else who repairs or operates the
   chosen part type gets a short Psychosis or stun ("it bites strangers"). This means overriding
   vanilla items, and it does nothing on subs that use modded parts.
2. **Drop the downside**, or make the cost the pick itself: it's exclusive with Pair Programming,
   and its bonus only applies to that one part.

The faithful version needs a Lua/C# helper mod.

## Personality traits per job

The trait pairs that already exist share one axis, **social versus solitary**: Deputy / Lone Wolf,
Swimming Instructor / Panic Speed. Several of the new ideas fit that axis and make natural pairs:

| Job | Social side | Solitary side |
|---|---|---|
| Captain | Delegator | Angry Leader |
| Engineer / Mechanic | Pair Programming | My Favourite Part (XML version) |
| Assistant | Streber (teacher's pet) | Multitasker (refuses one job) |
| Assistant (swim) | Swimming Instructor | Panic Speed |
| Anyone | | Alone with Myself |

### Captain: attitude (implemented, not yet tested in game)

The Attitude box is **Angry Leader** or **Delegator**. Lone Wolf and Deputy are out of the tree
(the old Deputy override in `Captain/talents-overrides.xml` is now unused).

- **Angry Leader:** the rest of the crew always gets +35% experience (`ExperienceGainMultiplier`,
  talent XP). The captain gains Psychosis (+0.4/s, net about +0.3/s after natural decay) while in
  the player sub with a crewmate within 600 units.
- **Delegator:** the rest of the crew always gets +15% experience. The captain gains Psychosis while
  outside the player sub with no crewmate within 2000 units.
- "In the sub" is `AbilityConditionInSubmarine submarinetype="Player"`, so wrecks, outposts and
  open water all count as outside.
- **My House** now checks the target, like Beat Cop (`targettypes="Enemy,InFriendlySubmarine"`):
  +50% damage to enemies inside your own sub, wherever you shoot from.
- Untested: `ExperienceGainMultiplier` (documented but unused by vanilla), `submarinetype="Player"`
  with `invert`.

### Captain: The Shakes (implemented, not yet tested in game)

One version per substance, each given at the start of every round: screen blur and distortion,
−20% `MovementSpeed` and −5% `SkillGainSpeed`.

- **Drunken Sailor → The Shakes (alcohol).** Cured by any alcohol: the talent checks for `drunk`, or
  `drunknodebuffs` (Drunken Sailor converts one into the other).
- **Sailor with No Name → The Shakes (tobacco).** Cured by smoking: a cigar in hand
  (`AbilityConditionHoldingItem tags="cigar"`, which matches tag or identifier per the game source)
  plus Psychosis Resistance. Edge case: holding a cigar while still resistant from rum also cures it.
- **Once per round:** a hidden marker per version (`theshakes_<kind>_given`, `resetbetweenrounds`).
  With both talents you get both versions, and each needs its own cure.
- Drunken Sailor's override is vanilla's talent plus The Shakes.

### Assistant (tree changes)

- **Escape Strategy** box: Skedaddle or Non-Threatening.
- **Mailman** removed. Rule: no bonuses tied to a specific mission type. Engineer's Station Engineer
  (Beacon missions) is the only other one left in the trees.
- **Bag It Up** (backpack recipe) added to the crafting subtree's first row.
- **Swimming History** box moved to the second tier of the primary tree.
- **Jack in the Box** removed (it no longer exists in vanilla).
- **Macrodosing** kept: the Endocrine Booster still exists in 1.15. Its broken text reference is fixed.

### Medical: attitude (implemented, not yet tested in game)

Uses the same **Attitude** box header as the Captain. Both are auras for crewmates within 600 units,
not the doctor:

- **Calming Presence:** −0.3 Psychosis/s and −5% skill gain.
- **Neurotic:** +0.15 Psychosis/s (net about +0.05/s after natural decay), +15% skill gain and
  +15% movement speed.

### Tree layout (applied)

Every Primary row has a theme. Talents that improve crafting live in the crafting trees.

- **Captain:** vices and leadership / trade and factions / command.
- **Security:** training / defending the sub / out in the open.
  Weaponsmith and Extra Powder are in crafting row 2.
- **Medical:** the doctor themself / emergency care / chemistry.
- **Engineer:** electrician (Station Engineer kept) / engineering by force.
  Fun With Fission and Weapon Artisan are in crafting row 2.
- **Mechanic:** repairs and the ship / heavy work / brawler.
  Crafting has a new Workshop row: Oiled Machinery, Mass Production, Tool Maintenance.
  Hull Fixer is now just +50% hull repair speed; its recipes duplicated Safety First and Modular Repairs.
- **Assistant:** crafting is split into odd jobs / borrowed recipes / pets and toys.

### Engineer: attitude (implemented, not yet tested in game)

The smart-ass lectures. The person lectured gets better at their own job but slowly gains Psychosis
(+0.15/s). The Engineer gets +10% skill gain for 3 minutes, refreshed while lecturing.

- **Well, Actually:** Security Officer within 3 m: +15% weapons skill gain, +10% damage (`AttackMultiplier`).
- **Second Opinion:** Medical Doctor within 3 m: +25% medical skill gain, +15% treatment strength
  (`MedicalItemApplyingMultiplier`, which affects treatments they give).
- **Both:** an Assistant within 3 m listens happily, and both get +20% skill gain with no Psychosis.
  This stacks with the 3-minute bonus.

Job detection works the same way as for the Mechanic (see below).

### Mechanic: attitude (implemented, not yet tested in game)

Bickering. While within 3 m of a matching crewmate, both get +15% skill gain, −5% movement and
+50% `SoundRangeMultiplier` (monsters hear you from further away).

- **Grumpy:** with Engineers or Assistants.
- **Knows Better:** with other Mechanics or Assistants.

How it detects jobs: `CharacterAbilityApplyStatusEffectsToAllies jobs="..."` buffs the matching crewmate
and drops a hidden `<talent>_ping` on everyone within 3 m of them. The Mechanic's talent reacts to its
own ping, and nobody else's does. A direct "is a Mechanic near me" check isn't possible: conditions
can't filter by job, and nearby-character effects only filter targets by species or tag.

Design rule from the user: traits reward and steer behaviour. Psychosis and monster attention are fine
costs; penalties to growth are not.

### Security: two pairs (implemented, not yet tested in game)

- **Gunnery Style:** Tandem Fire (vanilla, unchanged) or **Gunner's Flow**: +35% turret damage
  while no crewmate is within 800 units (8 m). This uses `OnAttack` + `AbilityConditionAttackData
  weapontype="Turret"`, the same hook vanilla Spec Ops excludes turrets with.
- **Hunting Style** (outside the sub): **Solo Hunter**, +25% non-turret damage when outside and no
  crewmate is within 2000 units (Lone Wolf's distance), or **Shepherd**: when outside with a crewmate
  within 600 units (vanilla's aura range), you and crewmates within 600 units get 20% resistance to
  damage, bleeding and burns. Allies can only be protected through an affliction, so it's resistance,
  not a damage multiplier.
- Untested in game: that turret shots count as the gunner's `OnAttack`, and how Shepherd's
  resistance feels against monster bites (bites are split into damage and bleeding).
- Still candidates for later: Got him!, Culling Protocol.

### Medical: how you use alien blood

Both are `OnApplyTreatment` + `AbilityConditionItem identifiers="alienblood"`, the pattern vanilla
Bloody Business already uses. Round-long afflictions follow vanilla Bedside Manner:
`strengthchange="0"` + `resetbetweenrounds="true"`.

- **Bloody Business**: on injection, if the patient doesn't already have the round buff, add a
  second Psychosis dose (+4/s for 15 s, mirroring alien blood) and give a round-long buff with 75%
  `resistancefor="oxygenlow"` (vanilla's Decreased Oxygen Consumption gene does this) and 75% for
  `bloodloss` (no vanilla use; test it, with a periodic `ReduceAffliction bloodloss` as fallback).
- **Blood Donor**: on injection, alien blood's Psychosis runs 60 s longer (15 s → 75 s = 500%), plus a
  Blood Pack (`antibloodloss2`). A round-long marker on the patient blocks a second pack from the
  same patient. Unlimited uses.
**Decided:** both replace the vanilla talents of the same name and sit in a "Blood Work" pick-one
box (`bloodwork`) in the Medical primary tree. Blood Donor extends only the Psychosis (15 s → 75 s),
not the blood restoration or the organ damage. Implemented in `BehaviouralTalents/Medical/`, but
not yet tested in game. To test:

- the `bloodybusinessbuff="lt 0.5"`-style affliction conditionals on the patient
- `resistancefor="bloodloss"`
- `delay` + `duration` on the talent's status effect
- that the Blood Pack goes to the doctor, not the patient
- that the trigger fires both from the health interface and from aiming and injecting

## Open questions

- What to do with the third specialisations (Politician, Grayshirt, Weapons Engineer, Frogman…) that
  the old mod dropped and vanilla still has.
- Where the vanilla talents missing from the old trees go (the viewer lists them per job).
- One personality pick per job, or several (e.g. attitude + vocation)?

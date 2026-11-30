# Encoding the yoga and dosha bank — guide for one batch

You are turning the owner's study notes on yogas and doshas into (a) machine-checkable rules for the ESHANA engine
and (b) a one-sentence traditional effect for each. The engine computes; it never interprets. The effect text goes
to the studio's reading reference, labelled as interpretation, never into the rule.

Repository: `/Users/abhikanap/Documents/Repositories/ESHANA` (do not edit any file outside `scripts/yogabank/batches/`).
Notes: one digest per note in a local working folder (`target/yogabank/digests/NNN.md`, made from the study notes; not committed) (the formation-bearing sections of the original note;
the original is `/Users/abhikanap/Documents/ChatGPT/Astrology/Jyothishya/Yogas & Doshas/<file>` if you need more).
Built-in rules already in the engine: `crates/eshana-engine/rulesets/yogas.yaml` (read its 28 ids; do not redefine
them — if a note is exactly one of them, classify it as `existing` with that id).

## Output (two files per batch)

1. `scripts/yogabank/batches/batch_NN.yaml`
   ```yaml
   yogas:
     - id: amala                     # lowercase snake_case, unique; add _raman / _bnn / _phaladipika / _rao only
       name: Amala yoga              # when the same name has a different rule in another source
       category: house_lord          # see categories below
       rule: "A natural benefic in the 10th from the lagna or from the Moon"   # the condition in plain words
       when: {any_of: [{count: {grahas: [$benefics], from: lagna, houses: [10]}}, {count: {grahas: [$benefics], from: moon, houses: [10]}}]}
       source: "B. V. Raman, Three Hundred Important Combinations, no. 61"      # book and entry, from the note
       note: "Raman requires the benefic to be unafflicted; affliction is not tested"   # only when something is left out
   doshas:
     - ...
   ```
2. `scripts/yogabank/batches/batch_NN.json` — one object per note in your batch, in order:
   ```json
   {"n": 12, "file": "Amala Yoga.md", "title": "Amala Yoga", "status": "encoded", "ids": ["amala"],
    "effect": "Traditionally read as a spotless reputation and lasting good name through one's work.",
    "caution": "Reputation can become a burden when it must be guarded.",
    "reason": ""}
   ```
   `status` is one of:
   - `encoded` — rule(s) written; `ids` lists them.
   - `existing` — the note is a rule the engine already has; `ids` gives the built-in id(s). Still write the effect.
   - `not_natal` — about choosing a moment (muhurta/election/journey), comparing two charts (matching), or a
     transit; `reason` says which. Still write the effect.
   - `not_computable` — needs something the engine cannot test (strength scores, ārūḍha, upagrahas such as Gulika
     or Māndi, daśā periods, a sibling's chart, a judgement word with no stated test, an index or overview note);
     `reason` says exactly what. Still write the effect if the note gives one; use "" if it is only an index.

   `effect`: ONE sentence, at most 30 words, of what the tradition associates with the yoga, in neutral reported
   wording ("Traditionally associated with …", "Read as …"). Take it from the note (its interpretation, pros/cons,
   "Traditional reading" or the book's line). Paraphrase; never copy more than a short phrase. No fortune-telling
   tone, no guarantees, no health or death predictions stated as fact: say what the text associates it with.
   `caution`: optional, the note's stated difficulty or shadow, ≤ 20 words, same tone.

## The rule language (whole-sign houses; house 1 is the reference sign itself)

Grahas: `sun moon mars mercury jupiter venus saturn rahu ketu` and `lagna` (the ascendant point, usable wherever a
graha is). References usable wherever a graha is named:
- `lord:N` the lord of the Nth house from the lagna; `lord:N@moon` / `lord:N@<graha>` counted from another point
- `dispositor:<graha>` the lord of the sign that graha occupies
- `navamsha_lord:<graha>` the lord of the sign that graha occupies in the navāṃśa (D9)
- `karaka:atma|amatya|bhratri|matri|putra|gnati|dara` (seven chara kārakas by degrees)
Sets usable in graha LISTS (`grahas:`, `by:`, `exclude:`): `$benefics` (Jupiter, Venus, Mercury, waxing Moon),
`$malefics` (Sun, Mars, Saturn, Rāhu, Ketu, waning Moon), `$seven` (Sun…Saturn), `$nine`.

House groups: kendra [1,4,7,10]; trikona [1,5,9]; dusthana [6,8,12]; upachaya [3,6,10,11]; panaphara [2,5,8,11];
apoklima [3,6,9,12]; maraka [2,7].

Conditions (write as YAML flow maps exactly like the examples; unknown keys are refused):
- `{in_house: {graha: G, from: REF, houses: [..]}}`  — G's house counted from REF (REF = lagna, moon, any graha or reference)
- `{in_sign: {graha: G, signs: [aries, …], kinds: [movable|fixed|dual|odd|even|fire|earth|air|water]}}` (either list)
- `{dignity: {graha: G, any_of: [exalted, debilitated, moolatrikona, own, friend, neutral, enemy]}}` (friend/enemy = natural relation to the sign lord)
- `{same_sign: [G1, G2, ...]}` — conjunction by sign
- `{aspects: {by: [G…|$set], to: G | 'house:N' | 'house:N@REF', min: 1, or_conjunct: false}}` — graha drishti
  (7th for all; Mars 4/8, Jupiter 5/9, Saturn 3/10, nodes as the engine's drishti pack). `or_conjunct: true` also counts
  being in the same sign ("associated with", "influenced by", "conjoined or aspected by").
- `{count: {grahas: [..], from: REF, houses: [..], min: 1, max: N}}` — how many of the listed grahas sit in those houses
  (the REF graha itself is never counted). "No malefic in the 7th": `{count: {grahas: [$malefics], from: lagna, houses: [7], min: 0, max: 0}}`.
- `{occupied: {from: REF, houses: [..], min: 1, exclude: [..]}}` / `{empty: {from: REF, houses: [..], exclude: [..]}}` (all nine grahas)
- `{all_in: {grahas: [..], from: REF, houses: [..]}}` — every listed graha in those houses (Nābhasa āśraya/ākṛti)
- `{sign_count: {grahas: [$seven], min: N, max: N}}` — distinct signs occupied (Nābhasa saṅkhyā: Vīṇā 7 … Gola 1)
- `{consecutive: {grahas: [$seven], from: REF, start: S, length: L, all_occupied: true}}` — all in L consecutive houses from house S, each occupied
- `{lord_in_house: {house: N, from: REF, houses: [..]}}`, `{lord_dignity: {house: N, from: REF, any_of: [..]}}`,
  `{lords_conjoined: {houses_a: [..], houses_b: [..], from: lagna}}` (a lord of group A shares a sign with a different lord of group B)
- `{parivartana: {kind: any|maha|khala|dainya, from: lagna}}`; `{between_nodes: {}}`
- `{combust: {graha: G}}`, `{retrograde: {graha: G}}`
- `{strong: {graha: G}}` — the engine's stated strength test (needs the lagna): not strong when debilitated, combust, in
  the 6th/8th/12th from the lagna, or (the Moon) within 72° of the Sun; otherwise strong with at least one of exalted,
  mūlatrikoṇa, own sign, a natural friend's sign, a kendra from the lagna, or vargottama. Use it wherever a rule asks
  for a strong, powerful or well-placed graha or lord.
- `{distinct: [G1, G2, ...]}` — the references name different grahas. Two roles ("Venus with the 7th lord", "the
  1st and 6th lords together") are two grahas: a graha holding both roles does not join itself.
- `{daytime: {}}` — born by day: the Sun above the horizon (on the ecliptic, between the descendant and the ascendant
  through the midheaven); `{not: {daytime: {}}}` is a night birth. Needs the lagna.
- `{paksha: {waxing: true}}`, `{tithi: {any_of: [1..30]}}` (16–30 = Kṛṣṇa 1–15; 15 Pūrṇimā, 30 Amāvāsyā),
  `{vara: {any_of: [sunday, …]}}` (weekday of birth, from sunrise)
- `{nakshatra: {graha: G, any_of: [Ashwini, 1, …], padas: [1..4]}}` — names exactly as: Ashwini, Bharani, Krittika, Rohini,
  Mrigashira, Ardra, Punarvasu, Pushya, Ashlesha, Magha, Purva Phalguni, Uttara Phalguni, Hasta, Chitra, Swati,
  Vishakha, Anuradha, Jyeshtha, Mula, Purva Ashadha, Uttara Ashadha, Shravana, Dhanishta, Shatabhisha,
  Purva Bhadrapada, Uttara Bhadrapada, Revati (or numbers 1–27)
- `{degrees: {graha: G, min: a, max: b}}` — degrees within the sign, [a, b)
- `{varga: {division: 9, condition: <any condition>}}` — evaluated in that divisional chart (D1–D12, 16, 20, 24, 27, 30, 40, 45, 60);
  `{vargottama: {graha: G, division: 9}}`
- `{all_of: [..]}`, `{any_of: [..]}`, `{not: <condition>}`
- `{for_each_graha: {grahas: [..], condition: <condition using $g>}}` — true if any listed graha satisfies it; reports those grahas

Conventions the engine applies:
- `exalted` in `dignity` means the exaltation sign: the mūlatrikoṇa portion inside it (the Moon in Taurus past 3°,
  Mercury in Virgo 15–20°) still counts as exalted. `moolatrikona` and `own` keep their portions.
- An "auspicious" or "favourable" house, where a book uses the word without defining it, is any house but the 6th, 8th
  and 12th (Phaladīpikā 1.17's own definition).
- A definition that cannot be fully tested takes `partial: "<the untested part>"`; the yoga is then reported as
  possible, never present. Every rule has worked cases in `crates/eshana-engine/tests/yoga_cases/` (see AUDIT.md).

## Policy

- Encode exactly what the note states as the formation, no more, no less. If the note gives two variants from
  different books that differ, write one definition per variant (`<name>_raman`, `<name>_phaladipika`, …) and say
  which in `source`. If they agree, one definition.
- "Strong", "powerful", "well placed", "unafflicted", "with strength": encode the stated placement/dignity and put
  the untested qualifier in `note` (e.g. "the strength requirement is not tested").
- "Aspect" = graha drishti. "Associated / connected / influenced" = `aspects` with `or_conjunct: true`.
  "Conjunct / with" = `same_sign`. Lords are counted from the lagna unless the note says otherwise.
  "Moon's sign lord" = `dispositor:moon`. "Lagna lord" = `lord:1`.
- A rule that names the ascendant sign or uses "for Aries rising …" only as an EXAMPLE is not a condition; read
  the general rule.
- Doshas (afflictions, arishta) go under `doshas:`; everything else under `yogas:`.
- Categories (pick one): lunar, solar, nabhasa, pancha_mahapurusha, raja, dhana, arishta, dosha, bhava (a house's
  significations), marriage, progeny, career, learning (also the arts), spiritual, parivartana, conjunction,
  birth_time (from tithi, nakshatra or vāra of birth), other. Pick by what the combination is about, never by its
  source: a Bhṛgu Nāḍī chain about wealth is `dhana`, one about teaching is `learning` (categories are shown to readers).
- BNN (Bhṛgu Nāḍī) combinations "A → B → C" or "A with B" relate grahas by sign: same sign, trines (1/5/9), 2nd/12th
  and 7th count as connected. Encode a chain as `all_of` of `in_house` links, e.g. B in houses [1,2,5,7,9,12] from A,
  unless the note states a narrower relation.
- Never invent a rule from the yoga's name. If the digest's formation is too vague to test, read the original note;
  if it is still vague, classify `not_computable` and say why.

## Check your work

Run, from the repository root:

    .venv/bin/python scripts/yogabank/check_batch.py scripts/yogabank/batches/batch_NN.yaml

Fix every PROBLEM. Review each "present in every sample" warning (a condition that is almost always true is
usually too loose) and each "NEVER EVALUABLE" (a reference that cannot be resolved). "Absent in all samples" is
fine for rare formations. Finish when the check prints no PROBLEM lines, and validate your JSON parses
(`python3 -c "import json; json.load(open('scripts/yogabank/batches/batch_NN.json'))"`).

In your final reply give: counts per status, the ids you wrote, and any note you were unsure about.

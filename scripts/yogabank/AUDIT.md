# Auditing the yoga and dosha bank — one batch

The owner found yogas reported that do not hold: Mridanga yoga was shown for a chart whose Jupiter and Mars are in
neither own nor exaltation signs, and whose lagna lord is not strong. Two causes, both now fixed in the engine:
the engine reported grahas from parts of a condition that failed, and the rule was encoded more loosely than the
note's formation (the strong lagna lord was "not tested"). Your job is to make every rule in your batch report a
yoga **only when the note's formation is met**, and to prove it with worked cases.

Read `scripts/yogabank/GUIDE.md` for the rule language; the additions below are new.

## What you edit (nothing else)

- `scripts/yogabank/batches/batch_NN.yaml` — the rules of your batch.
- `scripts/yogabank/batches/batch_NN.json` — only to keep `ids` in step when you add or drop a rule, and to remove
  source names from `effect` / `caution` text.
- `crates/eshana-engine/tests/yoga_cases/batch_NN.yaml` — the worked cases (create it; `batch_05.yaml` there is
  the model, from the Mridanga pilot).

Do not run `cargo`, `make` or `maturin`, and do not edit engine sources: other audits run at the same time.

## Inputs

- Your batch's notes: `batch_NN.json` lists each note (`n`, `file`). The digest is
  `target/yogabank/digests/NNN.md` (zero-padded `n`); the original note is
  `/Users/abhikanap/Documents/ChatGPT/Astrology/Jyothishya/Yogas & Doshas/<file>`. Read the original whenever the
  digest is thin; its "Exact formation" and any numbered book entries (often a second definition) are what count.
- Classical knowledge only to read a note correctly, never to replace what it states.

## Policy

1. **Encode the whole formation.** Every condition the note states is tested. New in the rule language:
   - `{strong: {graha: G}}` — the engine's stated strength test (no other "strong" exists). Not strong when
     debilitated, combust, in the 6th/8th/12th from the lagna, or (Moon) within 72° of the Sun; otherwise strong with
     at least one of: exalted, mūlatrikoṇa, own sign, natural friend's sign, a kendra from the lagna, vargottama.
     Use it for "strong", "powerful", "with strength", "well placed and strong".
   - `navamsha_lord:<ref>` — the lord of the sign `<ref>` occupies in the navāṃśa (usable wherever a graha is).
   - "Unafflicted" / "free from malefic influence": `{not: {aspects: {by: [$malefics], to: G, or_conjunct: true}}}`.
   - "Debilitated", "combust", "retrograde", "aspected by a benefic", "lord of the navāṃśa": all testable.
   - `{daytime: {}}` — a day birth (the Sun above the horizon); `{not: {daytime: {}}}` a night birth.
   - `exalted` covers the whole exaltation sign; an "auspicious" or "favourable" house is any but the 6th, 8th, 12th.
2. **When something essential still cannot be tested** (a daśā, an upagraha, ārūḍha, a numeric strength score, a
   judgement word with no test), keep the testable conditions and add `partial: "<the untested part, in plain
   words>"`. The engine then reports the yoga as *possible*, never as present. Do not use `partial` for a qualifier
   the language can test.
3. **Several definitions in one note** (workbook row, a numbered book entry, another book) that differ: one rule each.
   Add the missing ones. Keep existing ids (they key the readings); a new id takes a descriptive suffix
   (`mridanga_navamsha`), never a book name.
4. **No sources in anything shown to readers.** `name`, `rule`, `note`, `partial` and the JSON `effect`/`caution` must
   not mention a book, author, translator, workbook, row, entry number, appendix, "BNN"/"Bhrigu Nandi Nadi" as a
   label, or a website. Where two rules share a name, tell them apart by the formation: "Mridanga yoga (navāṃśa
   lord)", "Chamara yoga (1st house)". Keep the `source` field accurate; it stays in the file for maintainers and is
   not shown.
5. `note` says only what a reader needs about the test: how an ambiguous phrase was read ("one such graha is
   enough"), or a stated exception that is not applied. No "not tested" for things now testable.
6. Lords count from the lagna unless the note says otherwise; houses are whole signs.

## Worked cases (every rule)

For each rule, **first** read the note and write, in your own words, what must be true; **then** write the cases from
that, before looking at how the rule is encoded. Run them. Every disagreement is either a misreading in your case or a
fault in the encoding: decide which from the note, fix that, and say so in your report.

- At least one `present` chart and one `absent` near miss — a chart that differs from a present one in one way, so
  that exactly one stated condition fails. Add a near miss for each condition that is easy to get wrong (the
  dignity, the strength, the house count, the direction "from the Moon").
- A rule with alternatives (`any_of`, "or"): a present case for each alternative.
- Give `grahas:` on at least one present case per rule: exactly the grahas that make the formation.
- Charts must be possible: Mercury within 28° of the Sun, Venus within 47°, Ketu opposite Rāhu (left out, it is put
  there). Retrograde grahas: `retro: [..]` (not the Sun or Moon). Birth weekday: `vara: monday`.
- `why:` says in words why the formation is or is not met (signs, houses, dignities), so a reader can check it.

Run your cases (from the repository root, absolute paths):

    YOGA_PACK=$PWD/scripts/yogabank/batches/batch_NN.yaml \
    YOGA_CASES=$PWD/crates/eshana-engine/tests/yoga_cases/batch_NN.yaml \
    target/yoga-audit/yoga_cases --nocapture

and the batch check (parses, ids, how often each rule is present in 48 real births):

    .venv/bin/python scripts/yogabank/check_batch.py scripts/yogabank/batches/batch_NN.yaml

Finish only when every case passes, the check prints no PROBLEM, and every rule has a present and an absent case.
A rule present in 40% or more of the real births is suspicious: read its formation again and either tighten it or say
in your report why it is genuinely common.

## Report (your final reply)

- Counts: rules reviewed, rules whose condition changed, rules added, rules marked `partial`, cases written.
- For every rule whose condition changed: id, what was wrong, what it is now (one line each).
- Every `partial` rule and what is untested.
- Rules present in ≥ 40% of the samples and why they stay.
- Anything you were unsure about.

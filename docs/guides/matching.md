---
title: "Matching"
description: "Aṣṭakūṭa out of 36, the ten poruthams, the Nāḍī, Bhakūṭ, Gaṇa, Rajju and Vedha doshas with their stated cancellations, and who one chart matches across all 108 nakṣatra padas."
---

# Matching

```bash
eshana matching --a 1990-05-15,14:30,Asia/Kolkata,28.61,77.21 --b 1992-08-20,09:15,Asia/Kolkata,19.08,72.88
eshana report … --partner 1992-08-20,09:15,Asia/Kolkata,19.08,72.88 -o pair.html
```

```python
ChartEngine().matching(ctx_a, ctx_b, ayanamsha="lahiri")
```

The classical tables give the two partners different roles. ESHANA calls them `a` (the role the tables give the groom)
and `b` (the bride). Swapping them can change varna, vashya and gana.

| Kūṭa | Max | Rule (pack `vedic.matching.ashtakoota@0.2`) |
|---|---:|---|
| Varna | 1 | 1 when a's varna rank (by Moon sign element) is at least b's |
| Vashya | 2 | group table (chatuṣpada, mānava, jalacara, vanacara, kīṭa; Sagittarius and Capricorn split at 15°) |
| Tārā | 3 | 1.5 per direction when the count of nakshatras, mod 9, is not 3, 5 or 7 |
| Yoni | 4 | 14 × 14 animal matrix (symmetric) |
| Graha maitrī | 5 | the two Moon-sign lords' natural relationship |
| Gaṇa | 6 | deva, manuṣya, rākṣasa table |
| Bhakūṭ | 7 | 0 for 2/12, 5/9 and 6/8 sign distances |
| Nāḍī | 8 | 0 when both share a nāḍī |

The result also carries both charts and the Manglik doshas of each (from the lagna, Moon and Venus; cancellations are
not applied). Vashya and gaṇa tables differ between regions. The pack writes its tables out, so another school is
another pack. The accuracy suite recomputes the total from the YAML for 20 pairs.

## Who one chart matches

Matching depends on the two Moons only, so one chart is enough to say how it fares with every partner: a partner's
Moon can sit in any of the 108 nakṣatra padas, and each pada is scored against this chart.

```python
ChartEngine().match_scan(ctx, role="bride")   # or "groom"; without a role, both scans
```

```json
{"op": "match_scan", "chart": {…}, "role": "bride"}
```

`eshana report` adds the scan to every studio file (the person's gender picks the role; without one, both), on the
**Matching** page: a grid of the 27 nakṣatras by their four padas, each cell the Aṣṭakūṭa total and the dosha
that blocks it, a list of the best matches, and every factor for the pada you open.

For each pada (pack `vedic.matching.poruthams@0.1`, with the Aṣṭakūṭa and supplementary packs):

- **Aṣṭakūṭa**: the 36-point total, with a cancelled Nāḍī counted in full: 8 of 8. A cancelled Bhakūṭ or Gaṇa no
  longer objects but keeps the score its table gives. The score the tables give is kept beside the total:
  `table_total` for the whole, `table` on each dosha's kūṭa, and `restored` lists the kūṭas counted in full. The
  pack's `restore_kuta` names the doshas whose kūṭa comes back (Nāḍī).
- **The ten poruthams**: Dina, Gaṇa, Mahendra, Strī-dīrgha, Yoni, Rāśi, Rāśi adhipati, Vaśya, Rajju and Vedha, each
  agreeing or not, with its rule. Counts run from the bride's Moon nakṣatra (or sign) to the groom's.
- **Doshas and their stated cancellations**:

| Dosha | Formed when | Cancelled when |
|---|---|---|
| Nāḍī | both nakṣatras in the same nāḍī | the same Moon sign with different nakṣatras; the same nakṣatra in different signs; the same nakṣatra in different padas; different signs with the same lord (Gemini and Virgo, Taurus and Libra, Aries and Scorpio, Sagittarius and Pisces, Capricorn and Aquarius) |
| Bhakūṭ | the Moon signs 2/12, 5/9 or 6/8 | the same sign lord; the sign lords mutual friends |
| Gaṇa | Rākṣasa with Deva or Manuṣya | the same Moon sign with different nakṣatras; the same nakṣatra in different signs |
| Rajju | both nakṣatras in the same rajju (foot, waist, navel, neck, head) | Rāśi adhipati, Rāśi, Dina and Mahendra poruthams all agree |
| Vedha | the two nakṣatras are a vedha pair | no stated cancellation |

- **Verdict**: *not advised* while a Nāḍī or Rajju dosha stands after its cancellations, or the stars are in Vedha;
  otherwise graded by the Aṣṭakūṭa total: excellent (33+), good (25+), average (18+), low (under 18).
- **Reasons**: every pair carries `reasons`, the deciding one first. A *not advised* pair names the dosha that stands,
  why it formed and why each of its cancellations fails, for example: "Nāḍī dosha stands: both Moons are in Antya
  nāḍī (Swati and Vishakha). None of its cancellations applies: the Moon signs differ (Libra and Scorpio); the
  nakṣatras differ (Swati and Vishakha); Libra is ruled by Venus, Scorpio by Mars." A graded pair gives its score and
  grade, and each cancelled dosha says which condition cancelled it.

Each dosha in the result carries `detail` (why it is, or is not, formed) and `checks` (every stated cancellation, with
whether it holds and why), so a verdict can be checked step by step. The studio shows the reasons under the verdict
and in each pada's hover text. When
both Moons share a nakṣatra, the pada and sign reliefs above are applied; the star-specific exceptions some texts give
for a shared nakṣatra are not, and the result says so. Strī-dīrgha agrees beyond the 9th nakṣatra (some authorities
accept beyond the 7th); the supplementary pack uses the same threshold from 0.2.

The two-chart `matching` result carries the same factors under `poruthams`, with the roles from the classical tables:
`eshana report --partner` gives a woman's chart the bride's role.

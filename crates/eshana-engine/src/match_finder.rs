//! Who a chart matches: the ten poruthams, the doshas a match is screened for (Nadi, Bhakoot, Gana, Rajju, Vedha) with
//! their stated cancellations, the Aṣṭakūṭa score, and a verdict, for one pair of Moons or for every one of
//! the 108 nakṣatra padas a partner's Moon can occupy. Tables: `rulesets/matching-poruthams.yaml`, with the
//! Aṣṭakūṭa pack (`matching.yaml`) and the supplementary pack (Rajju groups, Vedha pairs, Mahendra counts).
//!
//! Roles follow the classical tables: counts run from the bride's Moon nakṣatra (or sign) to the groom's.

use crate::jyotish::{lord_of, natural_relation, sign_of};
use crate::matching::ashtakoota;
use crate::matching_ext::{in_vedha, rajju_of};
use crate::packs;
use crate::vedic;
use serde::Deserialize;
use serde_json::{json, Value};
use std::collections::BTreeMap;
use std::sync::OnceLock;

/// The pack, verbatim.
pub const SOURCE: &str = include_str!("../rulesets/matching-poruthams.yaml");

/// One porutham's rule text and parameters.
#[derive(Debug, Deserialize)]
pub struct PoruthamRule {
    /// The rule, in words.
    pub rule: String,
    /// Dina: remainders (count mod 9) that agree.
    #[serde(default)]
    pub pass_remainders: Vec<usize>,
    /// Strī-dīrgha: the groom's nakṣatra must be beyond this count.
    #[serde(default)]
    pub beyond: Option<usize>,
    /// Yoni: lowest agreeing score.
    #[serde(default)]
    pub min_score: Option<f64>,
    /// Rasi: positions of the groom's sign from the bride's that agree.
    #[serde(default)]
    pub pass_positions: Vec<usize>,
    /// Vasya: for each sign (0 = Aries), the signs amenable to it.
    #[serde(default)]
    pub amenable: Vec<Vec<usize>>,
}

/// A cancellation of a dosha.
#[derive(Debug, Deserialize)]
pub struct Cancellation {
    /// Id.
    pub id: String,
    /// The rule, in words.
    pub rule: String,
}

/// A dosha and its cancellations.
#[derive(Debug, Deserialize)]
pub struct DoshaRule {
    /// The dosha, in words.
    pub rule: String,
    /// Conditions that cancel it.
    pub cancellations: Vec<Cancellation>,
}

/// A grade by Aṣṭakūṭa total.
#[derive(Debug, Deserialize)]
pub struct Grade {
    /// Lowest total for the grade.
    pub min: f64,
    /// Grade name.
    pub grade: String,
}

/// The pack.
#[derive(Debug, Deserialize)]
pub struct Pack {
    /// Id.
    pub id: String,
    /// Version.
    pub version: String,
    /// The ten poruthams.
    pub poruthams: BTreeMap<String, PoruthamRule>,
    /// Doshas and cancellations.
    pub doshas: BTreeMap<String, DoshaRule>,
    /// Doshas that make a match not advised while uncancelled.
    pub blocking: Vec<String>,
    /// Grades, highest first.
    pub grades: Vec<Grade>,
}

/// The ten poruthams in display order.
pub const PORUTHAMS: [&str; 10] = [
    "dina",
    "gana",
    "mahendra",
    "stree_deergha",
    "yoni",
    "rasi",
    "rasi_adhipati",
    "vasya",
    "rajju",
    "vedha",
];

/// The pack, parsed once and checked: all ten poruthams, a vasya row per sign, five doshas, grades high to low.
#[must_use]
pub fn pack() -> &'static Pack {
    static P: OnceLock<Pack> = OnceLock::new();
    P.get_or_init(|| {
        let p: Pack =
            serde_norway::from_str(SOURCE).unwrap_or_else(|e| panic!("matching-poruthams.yaml: {e}"));
        for k in PORUTHAMS {
            assert!(p.poruthams.contains_key(k), "porutham {k}");
        }
        assert_eq!(p.poruthams["vasya"].amenable.len(), 12, "vasya rows");
        for k in ["nadi", "bhakoot", "gana", "rajju", "vedha"] {
            assert!(p.doshas.contains_key(k), "dosha {k}");
        }
        assert!(
            p.grades.windows(2).all(|w| w[0].min > w[1].min),
            "grades high to low"
        );
        p
    })
}

/// Rule id of the pack.
#[must_use]
pub fn rule() -> String {
    let p = pack();
    packs::rule_id(&p.id, &p.version)
}

/// Inclusive count along the 27 nakṣatras from `from` to `to` (1 when they are the same).
fn count27(from: usize, to: usize) -> usize {
    (to + 27 - from) % 27 + 1
}

/// Inclusive count along the 12 signs.
fn count12(from: usize, to: usize) -> usize {
    (to + 12 - from) % 12 + 1
}

fn is_rakshasa_pair(a: &str, b: &str) -> bool {
    a != b && (a == "rakshasa" || b == "rakshasa")
}

/// Both Moon-sign lords count each other natural friends.
fn mutual_friends(a: &str, b: &str) -> bool {
    a != b && natural_relation(a, b) == "friend" && natural_relation(b, a) == "friend"
}

/// The ten poruthams for a groom's and a bride's Moon longitudes (sidereal degrees).
#[must_use]
pub fn poruthams(groom: f64, bride: f64) -> Value {
    let p = pack();
    let m = packs::matching();
    let (ng, nb) = (vedic::nakshatra_of(groom), vedic::nakshatra_of(bride));
    let (sg, sb) = (sign_of(groom), sign_of(bride));
    let c = count27(nb.index, ng.index);
    let (lg, lb) = (lord_of(sg), lord_of(sb));
    let (gg, gb) = (&m.gana[ng.index], &m.gana[nb.index]);
    let yoni = ashtakoota(groom, bride)["kootas"]
        .as_array()
        .and_then(|k| k.iter().find(|x| x["koota"] == "yoni"))
        .and_then(|x| x["score"].as_f64())
        .unwrap_or(0.0);
    let pos = count12(sb, sg);
    let vasya = &p.poruthams["vasya"].amenable;
    let (rg, rb) = (rajju_of(ng.index), rajju_of(nb.index));
    let mut out = vec![];
    let mut push = |id: &str, agrees: bool, detail: Value| {
        out.push(json!({"id": id, "agrees": agrees, "rule": p.poruthams[id].rule, "detail": detail}));
    };
    push(
        "dina",
        p.poruthams["dina"].pass_remainders.contains(&(c % 9)),
        json!({"count_from_bride": c, "remainder": c % 9}),
    );
    push(
        "gana",
        !is_rakshasa_pair(gg, gb),
        json!({"groom": gg, "bride": gb}),
    );
    push(
        "mahendra",
        packs_mahendra().contains(&c),
        json!({"count_from_bride": c}),
    );
    let beyond = p.poruthams["stree_deergha"].beyond.unwrap_or(9);
    push(
        "stree_deergha",
        c > beyond,
        json!({"count_from_bride": c, "beyond": beyond}),
    );
    let min_yoni = p.poruthams["yoni"].min_score.unwrap_or(2.0);
    push(
        "yoni",
        yoni >= min_yoni,
        json!({"groom": m.yoni[ng.index], "bride": m.yoni[nb.index], "score": yoni}),
    );
    push(
        "rasi",
        p.poruthams["rasi"].pass_positions.contains(&pos),
        json!({"groom_sign_from_bride": pos}),
    );
    let adhipati = lg == lb || (natural_relation(lg, lb) != "enemy" && natural_relation(lb, lg) != "enemy");
    push(
        "rasi_adhipati",
        adhipati,
        json!({"groom_lord": lg, "bride_lord": lb, "groom_lord_to_bride_lord": natural_relation(lg, lb),
               "bride_lord_to_groom_lord": natural_relation(lb, lg)}),
    );
    let (bride_to_groom, groom_to_bride) = (vasya[sg].contains(&sb), vasya[sb].contains(&sg));
    push(
        "vasya",
        bride_to_groom || groom_to_bride,
        json!({"bride_sign_amenable_to_groom": bride_to_groom, "groom_sign_amenable_to_bride": groom_to_bride}),
    );
    push("rajju", rg != rb, json!({"groom": rg, "bride": rb}));
    push(
        "vedha",
        !in_vedha(ng.index, nb.index),
        json!({"groom": vedic::NAKSHATRAS[ng.index], "bride": vedic::NAKSHATRAS[nb.index]}),
    );
    let agree = out.iter().filter(|x| x["agrees"] == true).count();
    json!({"poruthams": out, "agree": agree, "of": 10})
}

fn packs_mahendra() -> &'static [usize] {
    &crate::matching_ext::pack().mahendra.counts
}

/// Grade name for an Aṣṭakūṭa total.
fn grade(total: f64) -> &'static str {
    pack()
        .grades
        .iter()
        .find(|g| total >= g.min)
        .map_or("low", |g| g.grade.as_str())
}

/// One pair, everything: the Aṣṭakūṭa score, the ten poruthams, each dosha with the cancellations that apply, and the
/// verdict. A cancellation lifts a dosha's objection but leaves the score as the tables give it: a cancelled Nāḍī still
/// scores 0 of 8.
#[must_use]
pub fn evaluate_pair(groom: f64, bride: f64) -> Value {
    let p = pack();
    let m = packs::matching();
    let k = ashtakoota(groom, bride);
    let por = poruthams(groom, bride);
    let (ng, nb) = (vedic::nakshatra_of(groom), vedic::nakshatra_of(bride));
    let (sg, sb) = (sign_of(groom), sign_of(bride));
    let (lg, lb) = (lord_of(sg), lord_of(sb));
    let score = |name: &str| -> f64 {
        k["kootas"]
            .as_array()
            .and_then(|a| a.iter().find(|x| x["koota"] == name))
            .and_then(|x| x["score"].as_f64())
            .unwrap_or(0.0)
    };
    let agrees = |id: &str| -> bool {
        por["poruthams"]
            .as_array()
            .and_then(|a| a.iter().find(|x| x["id"] == id))
            .is_some_and(|x| x["agrees"] == true)
    };
    let same_star = ng.index == nb.index;
    // which stated cancellation conditions hold for this pair
    let holds = |id: &str| -> bool {
        match id {
            "same_sign_different_nakshatra" => sg == sb && !same_star,
            "same_nakshatra_different_sign" => same_star && sg != sb,
            "same_nakshatra_different_pada" => same_star && ng.pada != nb.pada,
            "same_sign_lord" => sg != sb && lg == lb,
            "friendly_sign_lords" => sg != sb && mutual_friends(lg, lb),
            "four_poruthams" => ["rasi_adhipati", "rasi", "dina", "mahendra"]
                .iter()
                .all(|x| agrees(x)),
            _ => false,
        }
    };
    let present = |id: &str| -> bool {
        match id {
            "nadi" => m.nadi[ng.index] == m.nadi[nb.index],
            "bhakoot" => k["bhakoot_dosha"] == true,
            "gana" => score("gana") <= 1.0,
            "rajju" => rajju_of(ng.index) == rajju_of(nb.index),
            "vedha" => in_vedha(ng.index, nb.index),
            _ => false,
        }
    };
    let kuta = |id: &str| -> Value {
        match id {
            "nadi" | "bhakoot" | "gana" => json!({"score": score(id), "max": m.max[id]}),
            _ => Value::Null,
        }
    };
    let mut doshas = vec![];
    let mut blocking = vec![];
    for (id, d) in &p.doshas {
        let is = present(id);
        let cancelled_by: Vec<&str> = if is {
            d.cancellations
                .iter()
                .filter(|c| holds(&c.id))
                .map(|c| c.id.as_str())
                .collect()
        } else {
            vec![]
        };
        let stands = is && cancelled_by.is_empty();
        if stands && p.blocking.contains(id) {
            blocking.push(id.clone());
        }
        // a cancellation lifts the dosha's objection; its kūṭa keeps the score the table gives
        doshas.push(
            json!({"id": id, "rule": d.rule, "present": is, "cancelled_by": cancelled_by,
                           "stands": stands, "blocking": p.blocking.contains(id), "kuta": kuta(id)}),
        );
    }
    let total = k["total"].as_f64().unwrap_or(0.0);
    let verdict = if blocking.is_empty() {
        grade(total)
    } else {
        "not_advised"
    };
    json!({
        "ashtakoota": {"total": total, "max": 36,
                       "kootas": k["kootas"].as_array().map(|a| a.iter().map(|x| (x["koota"].as_str().unwrap_or("").to_string(), x["score"].clone())).collect::<serde_json::Map<_, _>>())},
        "poruthams": por,
        "doshas": doshas,
        "blocking": blocking,
        "verdict": verdict,
        // both Moons in one nakṣatra: the Nāḍī relief for different padas or signs is applied above; the star-specific
        // exceptions some texts give for a shared star are not
        "eka_nakshatra": same_star,
        "groom_moon": {"nakshatra": vedic::NAKSHATRAS[ng.index], "pada": ng.pada, "sign": sg},
        "bride_moon": {"nakshatra": vedic::NAKSHATRAS[nb.index], "pada": nb.pada, "sign": sb},
    })
}

/// The person's role in the classical tables.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Role {
    /// The person takes the groom's role; candidates are brides.
    Groom,
    /// The person takes the bride's role; candidates are grooms.
    Bride,
}

/// Every nakṣatra pada a partner's Moon can occupy (108), evaluated against `moon` in `role`. A pada is evaluated at
/// its middle; where the Aṣṭakūṭa vashya changes inside it (Sagittarius and Capricorn at 15°), both ends are evaluated
/// and the lower total is used.
#[must_use]
pub fn partner_scan(moon: f64, role: Role) -> Value {
    let span = 360.0 / 108.0;
    let mut rows = vec![];
    for i in 0..108 {
        let start = i as f64 * span;
        let at = |lon: f64| match role {
            Role::Bride => evaluate_pair(lon, moon),
            Role::Groom => evaluate_pair(moon, lon),
        };
        let (lo, hi) = (at(start + 0.01), at(start + span - 0.01));
        let (tl, th) = (
            lo["ashtakoota"]["total"].as_f64().unwrap_or(0.0),
            hi["ashtakoota"]["total"].as_f64().unwrap_or(0.0),
        );
        let mut r = if th < tl { hi } else { lo };
        // the rule texts are given once, at the top of the scan
        if let Some(a) = r["doshas"].as_array_mut() {
            for x in a.iter_mut().filter_map(Value::as_object_mut) {
                x.remove("rule");
            }
        }
        if let Some(a) = r["poruthams"]["poruthams"].as_array_mut() {
            for x in a.iter_mut().filter_map(Value::as_object_mut) {
                x.remove("rule");
            }
        }
        let n = vedic::nakshatra_of(start + span / 2.0);
        r["candidate"] = json!({"nakshatra": vedic::NAKSHATRAS[n.index], "index": n.index, "pada": n.pada,
                                "sign": sign_of(start + span / 2.0), "from_deg": start, "to_deg": start + span});
        if (tl - th).abs() > 1e-9 {
            r["varies_within_pada"] = json!({"total_low": tl.min(th), "total_high": tl.max(th)});
        }
        rows.push(r);
    }
    let me = vedic::nakshatra_of(moon);
    let count = |v: &str| rows.iter().filter(|r| r["verdict"] == v).count();
    let summary = json!({"excellent": count("excellent"), "good": count("good"), "average": count("average"),
                         "low": count("low"), "not_advised": count("not_advised")});
    let p = pack();
    json!({
        "role": match role { Role::Groom => "groom", Role::Bride => "bride" },
        "moon": {"longitude_deg": moon, "nakshatra": vedic::NAKSHATRAS[me.index], "pada": me.pada, "sign": sign_of(moon)},
        "candidates": rows,
        "summary": summary,
        "blocking": p.blocking,
        "poruthams": p.poruthams.iter().map(|(id, x)| (id.clone(), json!(x.rule))).collect::<serde_json::Map<_, _>>(),
        "grades": p.grades.iter().map(|g| json!({"min": g.min, "grade": g.grade})).collect::<Vec<_>>(),
        "doshas": p.doshas.iter().map(|(id, d)| (id.clone(), json!({"rule": d.rule, "cancellations": d.cancellations.iter().map(|c| json!({"id": c.id, "rule": c.rule})).collect::<Vec<_>>()}))).collect::<serde_json::Map<_, _>>(),
        "rule_version": [rule(), crate::matching_ext::rule(), packs::rule_id(&packs::matching().id, &packs::matching().version)],
        "note": "Each partner nakṣatra pada stands for every birth with the Moon there. Counts run from the bride's Moon to the groom's. A cancelled dosha no longer blocks the match, but its kūṭa keeps the score the tables give: a cancelled Nāḍī still scores 0 of 8.",
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Middle of a nakṣatra pada (index 0–26, pada 1–4).
    fn at(nak: usize, pada: usize) -> f64 {
        nak as f64 * 360.0 / 27.0 + (pada as f64 - 0.5) * 360.0 / 108.0
    }
    fn dosha<'a>(v: &'a Value, id: &str) -> &'a Value {
        v["doshas"]
            .as_array()
            .unwrap()
            .iter()
            .find(|d| d["id"] == id)
            .unwrap()
    }
    fn agrees(v: &Value, id: &str) -> bool {
        v["poruthams"]["poruthams"]
            .as_array()
            .unwrap()
            .iter()
            .any(|p| p["id"] == id && p["agrees"] == true)
    }

    #[test]
    fn the_pack_loads() {
        assert_eq!(pack().poruthams.len(), 10);
        assert!(rule().starts_with("vedic.matching.poruthams@"));
    }

    #[test]
    fn same_nakshatra_same_pada_keeps_nadi_and_rajju() {
        let v = evaluate_pair(at(0, 1), at(0, 1)); // both Ashwini 1, Aries
        assert_eq!(dosha(&v, "nadi")["present"], true);
        assert_eq!(dosha(&v, "nadi")["stands"], true); // no cancellation: same pada, same sign
        assert_eq!(dosha(&v, "rajju")["stands"], true); // dina fails (count 1), so the four-porutham relief fails
        assert_eq!(v["verdict"], "not_advised");
    }

    #[test]
    fn same_nakshatra_different_pada_or_sign_cancels_nadi() {
        let v = evaluate_pair(at(0, 3), at(0, 1)); // Ashwini 3 and Ashwini 1
        assert_eq!(
            dosha(&v, "nadi")["cancelled_by"],
            json!(["same_nakshatra_different_pada"])
        );
        // Krittika 1 (Aries) and Krittika 2 (Taurus): a different sign and a different pada
        let v = evaluate_pair(at(2, 1), at(2, 2));
        let by = dosha(&v, "nadi")["cancelled_by"].clone();
        assert!(
            by.as_array()
                .unwrap()
                .contains(&json!("same_nakshatra_different_sign")),
            "{by}"
        );
        assert!(
            by.as_array()
                .unwrap()
                .contains(&json!("same_nakshatra_different_pada")),
            "{by}"
        );
        // the cancellation lifts the objection; the score still shows 0 of 8
        assert_eq!(dosha(&v, "nadi")["stands"], false);
        assert_eq!(dosha(&v, "nadi")["kuta"], json!({"score": 0.0, "max": 8.0}));
        assert_eq!(v["ashtakoota"]["kootas"]["nadi"], json!(0.0));
        assert!(v["ashtakoota"].get("adjusted").is_none());
    }

    #[test]
    fn nadi_is_cancelled_by_exactly_the_four_classical_conditions() {
        let nadi = |g: f64, b: f64| dosha(&evaluate_pair(g, b), "nadi").clone();
        // same sign, different nakshatras: Swati 1 and Vishakha 1, both Libra, both Antya
        let d = nadi(at(14, 1), at(15, 1));
        assert_eq!(d["present"], true);
        assert_eq!(d["cancelled_by"], json!(["same_sign_different_nakshatra"]));
        // same nakshatra, different signs: Krittika 1 (Aries) and Krittika 2 (Taurus); the padas differ too
        let d = nadi(at(2, 1), at(2, 2));
        assert_eq!(
            d["cancelled_by"],
            json!(["same_nakshatra_different_sign", "same_nakshatra_different_pada"])
        );
        // different signs with one lord: Ardra (Gemini) and Hasta (Virgo), both Adi, both ruled by Mercury
        let d = nadi(at(5, 2), at(12, 2));
        assert_eq!(d["cancelled_by"], json!(["same_sign_lord"]));
        // Rohini (Taurus) and Swati (Libra), Venus; Mula (Sagittarius) and Purva Bhadrapada 4 (Pisces), Jupiter
        assert_eq!(
            nadi(at(3, 2), at(14, 2))["cancelled_by"],
            json!(["same_sign_lord"])
        );
        assert_eq!(
            nadi(at(18, 2), at(24, 4))["cancelled_by"],
            json!(["same_sign_lord"])
        );
        // friendly sign lords alone do not cancel Nadi: Pushya (Cancer, Moon) and Purva Phalguni (Leo, Sun), both Madhya
        let v = evaluate_pair(at(7, 2), at(10, 2));
        assert_eq!(dosha(&v, "nadi")["stands"], true);
        assert_eq!(v["verdict"], "not_advised");
        // but they do cancel the Bhakoot (Cancer and Leo are 2/12)
        assert_eq!(
            dosha(&v, "bhakoot")["cancelled_by"],
            json!(["friendly_sign_lords"])
        );
    }

    #[test]
    fn the_verdict_is_graded_on_the_unchanged_score() {
        // Swati 1 and Vishakha 1: Nadi cancelled, so not blocked; graded on the score with Nadi at 0
        let v = evaluate_pair(at(15, 1), at(14, 1));
        assert!(v["blocking"].as_array().unwrap().is_empty(), "{}", v["blocking"]);
        let total = v["ashtakoota"]["total"].as_f64().unwrap();
        assert_eq!(v["verdict"], grade(total));
        assert!(total <= 28.0);
    }

    #[test]
    fn vedha_blocks_and_different_nadis_pass() {
        let v = evaluate_pair(at(17, 2), at(0, 2)); // groom Jyeshtha, bride Ashwini: a vedha pair
        assert_eq!(dosha(&v, "vedha")["stands"], true);
        assert_eq!(v["verdict"], "not_advised");
        let v = evaluate_pair(at(1, 2), at(0, 2)); // groom Bharani (Madhya), bride Ashwini (Adi)
        assert_eq!(dosha(&v, "nadi")["present"], false);
        assert!(agrees(&v, "dina")); // count 2, remainder 2
        assert!(!agrees(&v, "mahendra"));
        assert!(!agrees(&v, "stree_deergha"));
        assert!(agrees(&v, "rajju")); // pada (foot) and kati (waist)
    }

    #[test]
    fn rajju_relief_needs_four_poruthams() {
        // bride Pushya (Cancer), groom Bharani (Aries): both kati rajju; count 22 (dina remainder 4, mahendra),
        // groom's sign 10th from the bride's (rasi), Moon and Mars not enemies (rasi adhipati): the rajju is set aside
        let v = evaluate_pair(at(1, 2), at(7, 2));
        assert_eq!(dosha(&v, "rajju")["present"], true);
        assert_eq!(dosha(&v, "rajju")["cancelled_by"], json!(["four_poruthams"]));
        // but both are Madhya nadi, with no relief (different signs, Moon and Mars not mutual friends)
        assert_eq!(dosha(&v, "nadi")["stands"], true);
        assert_eq!(v["blocking"], json!(["nadi"]));
    }

    #[test]
    fn bhakoot_relief_by_a_common_lord() {
        // Aries and Scorpio Moons are 6/8 but both ruled by Mars
        let v = evaluate_pair(at(0, 2), at(16, 2)); // groom Ashwini (Aries), bride Anuradha (Scorpio)
        assert_eq!(dosha(&v, "bhakoot")["present"], true);
        assert_eq!(dosha(&v, "bhakoot")["cancelled_by"], json!(["same_sign_lord"]));
    }

    #[test]
    fn the_scan_covers_108_padas_in_order() {
        let s = partner_scan(at(5, 1), Role::Bride);
        let c = s["candidates"].as_array().unwrap();
        assert_eq!(c.len(), 108);
        for (i, r) in c.iter().enumerate() {
            assert_eq!(r["candidate"]["index"], i / 4);
            assert_eq!(r["candidate"]["pada"], i % 4 + 1);
        }
        let total: u64 = ["excellent", "good", "average", "low", "not_advised"]
            .iter()
            .map(|k| s["summary"][k].as_u64().unwrap())
            .sum();
        assert_eq!(total, 108);
        // the person's own nakṣatra and pada as a partner: nadi and rajju stand, not advised
        assert_eq!(c[20]["verdict"], "not_advised");
        // in the scan the person is the bride, so each candidate is the groom
        assert_eq!(c[0]["groom_moon"]["nakshatra"], "Ashwini");
        assert_eq!(c[0]["bride_moon"]["nakshatra"], "Ardra");
        let g = partner_scan(at(5, 1), Role::Groom);
        assert_eq!(g["candidates"][0]["bride_moon"]["nakshatra"], "Ashwini");
    }
}

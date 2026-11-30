//! Who a chart matches: the ten poruthams, the doshas a match is screened for (Nadi, Bhakoot, Gana, Rajju, Vedha) with
//! their stated cancellations, the Aṣṭakūṭa score (a cancelled Nāḍī counted in full), and a verdict with its
//! reasons, for one pair of Moons or for every one of the 108 nakṣatra padas a partner's Moon can occupy. Tables:
//! `rulesets/matching-poruthams.yaml`, with the Aṣṭakūṭa pack (`matching.yaml`) and the supplementary pack (Rajju
//! groups, Vedha pairs, Mahendra counts).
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
    /// Doshas whose kūṭa counts in full once the dosha is cancelled (Nāḍī).
    #[serde(default)]
    pub restore_kuta: Vec<String>,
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
        for k in &p.restore_kuta {
            assert!(
                ["nadi", "bhakoot", "gana"].contains(&k.as_str()),
                "restore_kuta {k}: only a dosha with a kūṭa"
            );
        }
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

/// How a grade reads with its range, for the verdict's reason ("good (25 or more, under 33)").
fn grade_range(g: &str) -> String {
    let gs = &pack().grades;
    let i = gs.iter().position(|x| x.grade == g).unwrap_or(gs.len() - 1);
    let min = gs[i].min;
    match (i, min > 0.0) {
        (0, _) => format!("{g} ({} or more)", num(min)),
        (_, true) => format!("{g} ({} or more, under {})", num(min), num(gs[i - 1].min)),
        (_, false) => format!("{g} (under {})", num(gs[i - 1].min)),
    }
}

/// A score as it reads: 28, 17.5.
fn num(x: f64) -> String {
    if x.fract() == 0.0 {
        format!("{x:.0}")
    } else {
        format!("{x}")
    }
}

/// "a", "a and b", "a, b and c".
fn join_and(xs: &[String]) -> String {
    match xs.len() {
        0 => String::new(),
        1 => xs[0].clone(),
        n => format!("{} and {}", xs[..n - 1].join(", "), xs[n - 1]),
    }
}

/// A graha id as a name ("venus" → "Venus").
fn graha_name(id: &str) -> String {
    let mut c = id.chars();
    c.next()
        .map(|f| f.to_uppercase().chain(c).collect())
        .unwrap_or_default()
}

/// The display name of a nāḍī, gaṇa or rajju id from the packs.
fn label(id: &str) -> &str {
    match id {
        "adi" => "Ādi",
        "madhya" => "Madhya",
        "antya" => "Antya",
        "deva" => "Deva",
        "manushya" => "Manuṣya",
        "rakshasa" => "Rākṣasa",
        "pada" => "Pāda (foot)",
        "kati" => "Kaṭi (waist)",
        "nabhi" => "Nābhi (navel)",
        "kantha" => "Kaṇṭha (neck)",
        "shiras" => "Śiras (head)",
        other => other,
    }
}

/// The display name of a dosha.
fn dosha_name(id: &str) -> &str {
    match id {
        "nadi" => "Nāḍī",
        "bhakoot" => "Bhakūṭ",
        "gana" => "Gaṇa",
        "rajju" => "Rajju",
        "vedha" => "Vedha",
        other => other,
    }
}

/// One pair, everything: the Aṣṭakūṭa score, the ten poruthams, each dosha with why it formed and each of its
/// cancellations checked (with why it holds or fails), the verdict and the reasons for it. A cancelled dosha no longer
/// objects. A cancelled Nāḍī (the pack's `restore_kuta`) also counts in full, 8 of 8 with the table's 0 kept beside it;
/// a cancelled Bhakūṭ or Gaṇa keeps the score its table gives.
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
    let sn = |s: usize| crate::astro::SIGNS[s % 12];
    let (kb, kg) = (vedic::NAKSHATRAS[nb.index], vedic::NAKSHATRAS[ng.index]);
    // the two stars as a phrase, bride first: "Swati and Vishakha", or "Swati" when they share one
    let stars = if same_star {
        kb.to_string()
    } else {
        format!("{kb} and {kg}")
    };
    // why a dosha is, or is not, formed
    let detail = |id: &str| -> String {
        match id {
            "nadi" => {
                let (a, b) = (m.nadi[nb.index].as_str(), m.nadi[ng.index].as_str());
                if a == b {
                    format!("both Moons are in {} nāḍī ({stars})", label(a))
                } else {
                    format!("{kb} is {} nāḍī, {kg} {}", label(a), label(b))
                }
            }
            "bhakoot" => {
                if sg == sb {
                    format!("both Moons are in {}", sn(sb))
                } else {
                    let (x, y) = (count12(sb, sg), count12(sg, sb));
                    format!(
                        "the Moon signs are {}/{} from each other ({} and {})",
                        x.min(y),
                        x.max(y),
                        sn(sb),
                        sn(sg)
                    )
                }
            }
            "gana" => format!(
                "{} ({kb}) with {} ({kg})",
                label(&m.gana[nb.index]),
                label(&m.gana[ng.index])
            ),
            "rajju" => {
                let (a, b) = (rajju_of(nb.index), rajju_of(ng.index));
                if a == b {
                    format!("both Moons are in the {} rajju ({stars})", label(a))
                } else {
                    format!("{kb} is in the {} rajju, {kg} in the {}", label(a), label(b))
                }
            }
            "vedha" if in_vedha(ng.index, nb.index) => format!("{stars} are a vedha pair"),
            "vedha" => format!("{stars} are not a vedha pair"),
            _ => String::new(),
        }
    };
    let relation = |a: &str, b: &str| match natural_relation(a, b) {
        "friend" => "a friend",
        "enemy" => "an enemy",
        _ => "neutral",
    };
    // why a stated cancellation holds for this pair, or why it fails
    let why = |id: &str, h: bool| -> String {
        match (id, h) {
            ("same_sign_different_nakshatra", true) => {
                format!("both Moons are in {}, in different nakṣatras ({stars})", sn(sb))
            }
            ("same_sign_different_nakshatra", false) if sg != sb => {
                format!("the Moon signs differ ({} and {})", sn(sb), sn(sg))
            }
            ("same_sign_different_nakshatra", false) => format!("both Moons are in one nakṣatra ({kb})"),
            ("same_nakshatra_different_sign", true) => {
                format!("both Moons are in {kb}, one in {} and one in {}", sn(sb), sn(sg))
            }
            ("same_nakshatra_different_sign" | "same_nakshatra_different_pada", false) if !same_star => {
                format!("the nakṣatras differ ({stars})")
            }
            ("same_nakshatra_different_sign", false) => format!("both Moons are in one sign ({})", sn(sb)),
            ("same_nakshatra_different_pada", true) => {
                format!("both Moons are in {kb}, in padas {} and {}", nb.pada, ng.pada)
            }
            ("same_nakshatra_different_pada", false) => format!("both Moons are in {kb} pada {}", nb.pada),
            ("same_sign_lord", true) => {
                format!("{} and {} are both ruled by {}", sn(sb), sn(sg), graha_name(lb))
            }
            ("same_sign_lord" | "friendly_sign_lords", false) if sg == sb => {
                format!("both Moons are in one sign ({}), not two signs", sn(sb))
            }
            ("same_sign_lord", false) => format!(
                "{} is ruled by {}, {} by {}",
                sn(sb),
                graha_name(lb),
                sn(sg),
                graha_name(lg)
            ),
            ("friendly_sign_lords", true) => format!(
                "{} and {} count each other friends",
                graha_name(lb),
                graha_name(lg)
            ),
            ("friendly_sign_lords", false) if lg == lb => {
                format!("one graha, {}, rules both signs", graha_name(lb))
            }
            ("friendly_sign_lords", false) => format!(
                "{} counts {} {}, and {} counts {} {}",
                graha_name(lb),
                graha_name(lg),
                relation(lb, lg),
                graha_name(lg),
                graha_name(lb),
                relation(lg, lb)
            ),
            ("four_poruthams", true) => "rāśi adhipati, rāśi, dina and mahendra all agree".into(),
            ("four_poruthams", false) => {
                let fails: Vec<String> = [
                    ("rasi_adhipati", "rāśi adhipati"),
                    ("rasi", "rāśi"),
                    ("dina", "dina"),
                    ("mahendra", "mahendra"),
                ]
                .iter()
                .filter(|(x, _)| !agrees(x))
                .map(|(_, t)| (*t).to_string())
                .collect();
                let verb = if fails.len() == 1 { "does" } else { "do" };
                format!("{} {verb} not agree", join_and(&fails))
            }
            _ => id.replace('_', " "),
        }
    };
    // the kūṭa scores as counted: the table's, with a cancelled Nāḍī (restore_kuta) counted in full
    let mut kootas: serde_json::Map<String, Value> = k["kootas"]
        .as_array()
        .map(|a| {
            a.iter()
                .map(|x| (x["koota"].as_str().unwrap_or("").to_string(), x["score"].clone()))
                .collect()
        })
        .unwrap_or_default();
    let table_total = k["total"].as_f64().unwrap_or(0.0);
    let mut total = table_total;
    let mut restored = vec![];
    let mut doshas = vec![];
    let mut blocking = vec![];
    let (mut blocks_why, mut lifted_why, mut lowers_why) = (vec![], vec![], vec![]);
    for (id, d) in &p.doshas {
        let is = present(id);
        let name = dosha_name(id);
        let because = detail(id);
        let checks: Vec<(String, bool, String)> = if is {
            d.cancellations
                .iter()
                .map(|c| {
                    let h = holds(&c.id);
                    (c.id.clone(), h, why(&c.id, h))
                })
                .collect()
        } else {
            vec![]
        };
        let cancelled_by: Vec<&str> = checks.iter().filter(|c| c.1).map(|c| c.0.as_str()).collect();
        let stands = is && cancelled_by.is_empty();
        let blocks = p.blocking.contains(id);
        let kuta = if matches!(id.as_str(), "nadi" | "bhakoot" | "gana") {
            let (table, max) = (score(id), m.max[id]);
            let counted = if is && !stands && p.restore_kuta.contains(id) {
                max
            } else {
                table
            };
            if counted > table {
                total += counted - table;
                kootas.insert(id.clone(), json!(counted));
                restored.push(id.clone());
            }
            json!({"score": counted, "max": max, "table": table})
        } else {
            Value::Null
        };
        if stands {
            // each distinct reason a cancellation fails, in the pack's order
            let mut fails: Vec<String> = vec![];
            for c in &checks {
                if !fails.contains(&c.2) {
                    fails.push(c.2.clone());
                }
            }
            let line = if fails.is_empty() {
                format!("{name} dosha stands: {because}, which has no stated cancellation.")
            } else {
                format!(
                    "{name} dosha stands: {because}. None of its cancellations applies: {}.",
                    fails.join("; ")
                )
            };
            if blocks {
                blocking.push(id.clone());
                blocks_why.push(line);
            } else {
                let k = &kuta;
                lowers_why.push(format!(
                    "{line} It does not block the match; its kūṭa scores {} of {}.",
                    num(k["score"].as_f64().unwrap_or(0.0)),
                    num(k["max"].as_f64().unwrap_or(0.0))
                ));
            }
        } else if is {
            let by: Vec<String> = checks.iter().filter(|c| c.1).map(|c| c.2.clone()).collect();
            let (sc, mx, tb) = (
                num(kuta["score"].as_f64().unwrap_or(0.0)),
                num(kuta["max"].as_f64().unwrap_or(0.0)),
                num(kuta["table"].as_f64().unwrap_or(0.0)),
            );
            let points = if kuta.is_null() {
                String::new()
            } else if restored.contains(id) {
                format!(" Its kūṭa counts {sc} of {mx} (the table gives {tb}).")
            } else {
                format!(" It no longer objects, but its kūṭa keeps the table's {sc} of {mx}.")
            };
            lifted_why.push(format!(
                "{name} dosha cancelled: {because}, but {}.{points}",
                by.join("; ")
            ));
        }
        doshas.push(json!({
            "id": id, "rule": d.rule, "present": is, "detail": because,
            "checks": checks.iter().map(|c| json!({"id": c.0, "holds": c.1, "why": c.2})).collect::<Vec<_>>(),
            "cancelled_by": cancelled_by, "stands": stands, "blocking": blocks, "kuta": kuta,
        }));
    }
    let verdict = if blocking.is_empty() {
        grade(total)
    } else {
        "not_advised"
    };
    // the reasons for the verdict, the deciding one first
    let mut reasons = vec![];
    if blocking.is_empty() {
        let counted = if restored.is_empty() {
            String::new()
        } else {
            let names: Vec<String> = restored.iter().map(|x| dosha_name(x).to_string()).collect();
            format!(", counting the cancelled {} in full", join_and(&names))
        };
        reasons.push(format!(
            "No blocking dosha stands, so the match is graded by its score: {} of 36{counted}, which is {}.",
            num(total),
            grade_range(verdict)
        ));
    } else {
        reasons.extend(blocks_why);
        reasons.push(format!(
            "A blocking dosha that stands makes the match not advised, whatever the score ({} of 36).",
            num(total)
        ));
    }
    reasons.extend(lifted_why);
    reasons.extend(lowers_why);
    json!({
        "ashtakoota": {"total": total, "table_total": table_total, "max": 36, "kootas": kootas, "restored": restored},
        "poruthams": por,
        "doshas": doshas,
        "blocking": blocking,
        "verdict": verdict,
        "reasons": reasons,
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
        "restore_kuta": p.restore_kuta,
        "poruthams": p.poruthams.iter().map(|(id, x)| (id.clone(), json!(x.rule))).collect::<serde_json::Map<_, _>>(),
        "grades": p.grades.iter().map(|g| json!({"min": g.min, "grade": g.grade})).collect::<Vec<_>>(),
        "doshas": p.doshas.iter().map(|(id, d)| (id.clone(), json!({"rule": d.rule, "cancellations": d.cancellations.iter().map(|c| json!({"id": c.id, "rule": c.rule})).collect::<Vec<_>>()}))).collect::<serde_json::Map<_, _>>(),
        "rule_version": [rule(), crate::matching_ext::rule(), packs::rule_id(&packs::matching().id, &packs::matching().version)],
        "note": "Each partner nakṣatra pada stands for every birth with the Moon there. Counts run from the bride's Moon to the groom's. A cancelled dosha no longer objects. A cancelled Nāḍī also counts in full, 8 of 8 (the table's 0 is kept beside it as table); a cancelled Bhakūṭ or Gaṇa keeps the score its table gives. Each candidate gives the reasons for its verdict.",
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
        // the cancellation lifts the objection and the kūṭa counts in full; the table's 0 is kept beside it
        assert_eq!(dosha(&v, "nadi")["stands"], false);
        assert_eq!(
            dosha(&v, "nadi")["kuta"],
            json!({"score": 8.0, "max": 8.0, "table": 0.0})
        );
        assert_eq!(v["ashtakoota"]["kootas"]["nadi"], json!(8.0));
        assert!(v["ashtakoota"]["restored"]
            .as_array()
            .unwrap()
            .contains(&json!("nadi")));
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
    fn a_cancelled_nadi_counts_in_full_and_the_verdict_says_why() {
        // bride Swati 1, groom Vishakha 1, both Libra: Nadi (both Antya) and Gana (Deva with Rakshasa) are cancelled by
        // the same sign with different nakshatras; only the Nadi's 8 points come back, the Gana keeps its table score
        let v = evaluate_pair(at(15, 1), at(14, 1));
        assert!(v["blocking"].as_array().unwrap().is_empty(), "{}", v["blocking"]);
        let a = &v["ashtakoota"];
        let (total, table) = (a["total"].as_f64().unwrap(), a["table_total"].as_f64().unwrap());
        assert_eq!(total, table + 8.0);
        assert_eq!(a["restored"], json!(["nadi"]));
        let g = dosha(&v, "gana");
        assert_eq!(g["stands"], false);
        assert_eq!(g["kuta"]["score"], g["kuta"]["table"]);
        assert_eq!(v["verdict"], grade(total));
        let reasons: Vec<&str> = v["reasons"]
            .as_array()
            .unwrap()
            .iter()
            .map(|x| x.as_str().unwrap())
            .collect();
        assert!(reasons[0].starts_with("No blocking dosha stands"), "{reasons:?}");
        assert!(
            reasons[0].contains("counting the cancelled Nāḍī in full"),
            "{reasons:?}"
        );
        assert!(
            reasons.iter().any(|r| r.starts_with("Nāḍī dosha cancelled")
                && r.contains("both Moons are in Libra")
                && r.contains("8 of 8 (the table gives 0)")),
            "{reasons:?}"
        );
        assert!(
            reasons
                .iter()
                .any(|r| r.starts_with("Gaṇa dosha cancelled") && r.contains("keeps the table's")),
            "{reasons:?}"
        );
        // a cancelled Bhakoot keeps its 0 of 7: groom Ardra (Gemini), bride Swati (Libra), 5/9, Mercury and Venus friends
        let v = evaluate_pair(at(5, 1), at(14, 1));
        let b = dosha(&v, "bhakoot");
        assert_eq!(b["cancelled_by"], json!(["friendly_sign_lords"]));
        assert_eq!(b["kuta"], json!({"score": 0.0, "max": 7.0, "table": 0.0}));
        assert!(!v["ashtakoota"]["restored"]
            .as_array()
            .unwrap()
            .contains(&json!("bhakoot")));
    }

    #[test]
    fn a_not_advised_pair_names_the_dosha_and_why_no_cancellation_applies() {
        // bride Swati 1 (Libra), groom Vishakha 4 (Scorpio): both Antya, different signs, different lords
        let v = evaluate_pair(at(15, 4), at(14, 1));
        assert_eq!(v["verdict"], "not_advised");
        let n = dosha(&v, "nadi");
        assert_eq!(n["stands"], true);
        assert_eq!(n["kuta"], json!({"score": 0.0, "max": 8.0, "table": 0.0}));
        assert_eq!(n["checks"].as_array().unwrap().len(), 4);
        assert!(n["checks"]
            .as_array()
            .unwrap()
            .iter()
            .all(|c| c["holds"] == false));
        let first = v["reasons"][0].as_str().unwrap();
        assert!(
            first.starts_with("Nāḍī dosha stands: both Moons are in Antya nāḍī"),
            "{first}"
        );
        assert!(
            first.contains("Libra is ruled by Venus, Scorpio by Mars"),
            "{first}"
        );
        // the same star in another pada: Nadi cancelled, the shared rajju blocks, and the reason says which poruthams fail
        let v = evaluate_pair(at(14, 2), at(14, 1));
        assert_eq!(v["blocking"], json!(["rajju"]));
        let first = v["reasons"][0].as_str().unwrap();
        assert!(
            first.starts_with("Rajju dosha stands") && first.contains("dina and mahendra do not agree"),
            "{first}"
        );
        // Vedha has no stated cancellation, and says so
        let v = evaluate_pair(at(3, 1), at(14, 1)); // groom Rohini, bride Swati
        assert!(v["reasons"].as_array().unwrap().iter().any(|r| r
            .as_str()
            .unwrap()
            .starts_with("Vedha dosha stands")
            && r.as_str().unwrap().contains("no stated cancellation")));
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

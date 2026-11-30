//! Worked cases for every yoga and dosha (YOGA-AUDIT): charts written by hand from each rule's definition, with the
//! answer the definition gives, checked against the engine.
//!
//! Case files: `tests/yoga_cases/*.yaml`, a list of
//!
//! ```yaml
//! - id: mridanga
//!   present:                       # charts where the definition is met
//!     - why: Saturn in its own Capricorn in the 5th; the lagna lord Mercury exalted in Virgo, the lagna
//!       chart: {lagna: virgo 2, sun: libra 9, moon: aries 10, mars: gemini 27, mercury: virgo 10,
//!               jupiter: cancer 9, venus: scorpio 14, saturn: capricorn 18, rahu: sagittarius 1}
//!       grahas: [mercury, saturn]  # optional: exactly the grahas the engine must report
//!   absent:                        # near misses: one part of the definition fails
//!     - why: ...
//!       chart: {...}
//! ```
//!
//! A chart gives `SIGN DEGREE` for the lagna and the grahas (any sign name the engine reads; ketu is opposite rahu
//! when left out). Optional keys: `retro: [grahas]` (moving backwards), `vara: monday` (weekday of birth), and
//! `lagna: none` for a chart without a birth time. Every graha moves forwards unless listed in `retro`.
//!
//! Environment (used while auditing a batch, so the engine need not be rebuilt):
//! - `YOGA_PACK=<file>`: evaluate the definitions in that pack file instead of the built-in pack.
//! - `YOGA_CASES=<file>`: only the cases in that file.
use std::collections::{BTreeMap, BTreeSet};
use std::path::PathBuf;

use eshana_engine::jyotish::{sign_by_name, yogas_with, VChart};
use eshana_engine::packs::{self, YogaDef, Yogas};
use serde::Deserialize;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct RuleCases {
    id: String,
    #[serde(default)]
    present: Vec<Case>,
    #[serde(default)]
    absent: Vec<Case>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Case {
    why: String,
    chart: BTreeMap<String, String>,
    #[serde(default)]
    retro: Vec<String>,
    #[serde(default)]
    vara: Option<String>,
    #[serde(default)]
    grahas: Option<Vec<String>>,
}

const GRAHAS: [&str; 9] = [
    "sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu",
];
const VARAS: [&str; 7] = [
    "sunday",
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
];

fn longitude(spec: &str) -> Result<f64, String> {
    let (sign, deg) = spec
        .trim()
        .rsplit_once(' ')
        .ok_or_else(|| format!("'{spec}': write SIGN DEGREE, e.g. 'virgo 12.5'"))?;
    let s = sign_by_name(sign).ok_or_else(|| format!("'{spec}': unknown sign"))?;
    let d: f64 = deg.parse().map_err(|_| format!("'{spec}': bad degree"))?;
    if !(0.0..30.0).contains(&d) {
        return Err(format!("'{spec}': the degree must be 0 to under 30"));
    }
    Ok(30.0 * s as f64 + d)
}

fn chart(case: &Case) -> Result<VChart, String> {
    let mut c = VChart::default();
    for (k, v) in &case.chart {
        match k.as_str() {
            "lagna" if v.trim() == "none" => {}
            "lagna" => {
                let a = longitude(v)?;
                c.asc = Some(a);
                c.mc = Some((a + 270.0) % 360.0);
            }
            g if GRAHAS.contains(&g) => {
                c.lon.insert(g.into(), longitude(v)?);
            }
            other => return Err(format!("unknown chart key '{other}'")),
        }
    }
    if !case.chart.contains_key("lagna") {
        return Err("give the lagna (or 'lagna: none' for an untimed chart)".into());
    }
    if let (Some(r), false) = (c.lon.get("rahu").copied(), c.lon.contains_key("ketu")) {
        c.lon.insert("ketu".into(), (r + 180.0) % 360.0);
    }
    for g in GRAHAS {
        if !c.lon.contains_key(g) {
            return Err(format!("the chart has no {g}"));
        }
    }
    for g in &case.retro {
        if !GRAHAS[..7].contains(&g.as_str()) {
            return Err(format!("retro: '{g}' is not one of the seven grahas"));
        }
    }
    for g in GRAHAS {
        let speed = match g {
            "rahu" | "ketu" => -0.05,
            _ if case.retro.iter().any(|r| r == g) => -0.3,
            "moon" => 13.2,
            _ => 1.0,
        };
        c.speed.insert(g.into(), speed);
    }
    if let Some(v) = &case.vara {
        c.vara = Some(
            VARAS
                .iter()
                .position(|x| x.eq_ignore_ascii_case(v))
                .ok_or_else(|| format!("unknown vara '{v}'"))?,
        );
    }
    Ok(c)
}

fn root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
}

fn pack() -> Yogas {
    match std::env::var("YOGA_PACK") {
        Ok(f) => {
            let src = std::fs::read_to_string(&f).unwrap_or_else(|e| panic!("YOGA_PACK {f}: {e}"));
            // a batch file holds only the yogas/doshas lists: give it the pack header the parser expects
            let mut m: serde_norway::Mapping =
                serde_norway::from_str(&src).unwrap_or_else(|e| panic!("YOGA_PACK {f}: {e}"));
            for (k, v) in [("id", "audit"), ("version", "0")] {
                m.entry(k.into()).or_insert_with(|| v.into());
            }
            for k in ["yogas", "doshas"] {
                m.entry(k.into())
                    .or_insert_with(|| serde_norway::Value::Sequence(vec![]));
            }
            let src = serde_norway::to_string(&m).expect("a mapping serialises");
            packs::parse_yogas(&src).unwrap_or_else(|e| panic!("YOGA_PACK {f}: {e}"))
        }
        Err(_) => packs::yogas().clone(),
    }
}

fn case_files() -> Vec<PathBuf> {
    if let Ok(f) = std::env::var("YOGA_CASES") {
        return vec![PathBuf::from(f)];
    }
    let mut v: Vec<PathBuf> = std::fs::read_dir(root().join("tests/yoga_cases"))
        .map(|d| d.filter_map(|e| e.ok().map(|e| e.path())).collect())
        .unwrap_or_default();
    v.retain(|p| p.extension().is_some_and(|x| x == "yaml"));
    v.sort();
    v
}

fn load(path: &PathBuf) -> Vec<RuleCases> {
    let src = std::fs::read_to_string(path).unwrap_or_else(|e| panic!("{}: {e}", path.display()));
    serde_norway::from_str(&src).unwrap_or_else(|e| panic!("{}: {e}", path.display()))
}

fn evaluate(def: &YogaDef, c: &VChart) -> (Option<bool>, Vec<String>) {
    let one = Yogas {
        id: "case".into(),
        version: "0".into(),
        yogas: vec![def.clone()],
        doshas: vec![],
    };
    let v = yogas_with(c, &one);
    let r = &v["yogas"][0];
    let grahas = r["grahas"]
        .as_array()
        .map(|a| a.iter().filter_map(|x| x.as_str().map(String::from)).collect())
        .unwrap_or_default();
    (r["present"].as_bool(), grahas)
}

#[test]
fn every_case_holds() {
    let p = pack();
    let defs: BTreeMap<&str, &YogaDef> = p
        .yogas
        .iter()
        .chain(&p.doshas)
        .map(|d| (d.id.as_str(), d))
        .collect();
    let filtered = std::env::var("YOGA_PACK").is_ok();
    let (mut failures, mut checked) = (vec![], 0);
    for file in case_files() {
        let name = file.file_name().unwrap().to_string_lossy().to_string();
        for rc in load(&file) {
            let Some(def) = defs.get(rc.id.as_str()) else {
                if !filtered {
                    failures.push(format!("{name}: no definition '{}'", rc.id));
                }
                continue;
            };
            for (want, cases) in [(true, &rc.present), (false, &rc.absent)] {
                for case in cases {
                    checked += 1;
                    let label = format!(
                        "{name}: {} {} — {}",
                        rc.id,
                        if want { "present" } else { "absent" },
                        case.why
                    );
                    let c = match chart(case) {
                        Ok(c) => c,
                        Err(e) => {
                            failures.push(format!("{label}\n    chart: {e}"));
                            continue;
                        }
                    };
                    let (got, grahas) = evaluate(def, &c);
                    if got != Some(want) {
                        failures.push(format!("{label}\n    engine says {got:?}, reporting {grahas:?}"));
                        continue;
                    }
                    if let (true, Some(g)) = (want, &case.grahas) {
                        let a: BTreeSet<&String> = g.iter().collect();
                        let b: BTreeSet<&String> = grahas.iter().collect();
                        if a != b {
                            failures.push(format!("{label}\n    grahas {grahas:?}, the case expects {g:?}"));
                        }
                    }
                }
            }
        }
    }
    println!("{checked} cases checked");
    assert!(
        failures.is_empty(),
        "{} of {checked} cases fail:\n{}",
        failures.len(),
        failures.join("\n")
    );
}

/// Every definition in the built-in pack has at least one chart where it holds and one near miss where it does not.
#[test]
fn every_definition_has_cases() {
    if std::env::var("YOGA_PACK").is_ok() || std::env::var("YOGA_CASES").is_ok() {
        return;
    }
    let p = packs::yogas();
    let mut have: BTreeMap<String, (usize, usize)> = BTreeMap::new();
    for file in case_files() {
        for rc in load(&file) {
            let e = have.entry(rc.id.clone()).or_default();
            e.0 += rc.present.len();
            e.1 += rc.absent.len();
        }
    }
    let missing: Vec<String> = p
        .yogas
        .iter()
        .chain(&p.doshas)
        .filter_map(|d| match have.get(&d.id) {
            Some((a, b)) if *a > 0 && *b > 0 => None,
            Some((a, b)) => Some(format!("{} ({a} present, {b} absent)", d.id)),
            None => Some(format!("{} (no cases)", d.id)),
        })
        .collect();
    assert!(
        missing.is_empty(),
        "{} of {} definitions lack a present and an absent case:\n{}",
        missing.len(),
        p.yogas.len() + p.doshas.len(),
        missing.join("\n")
    );
}

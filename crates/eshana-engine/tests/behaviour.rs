//! Behavioural invariants from the vision document: no silent defaults, no invented birth times,
//! tropical/sidereal never merged, errors carry stable codes, and every derived value names its rule.

use eshana_engine::Engine;
use serde_json::{json, Value};

fn run(v: Value) -> Value {
    serde_json::from_str(&Engine::new().execute_json(&v.to_string())).unwrap()
}

fn kolkata() -> Value {
    json!({"date": "1992-05-28", "time": "20:05:00", "timezone": "Asia/Kolkata"})
}
fn hyd() -> Value {
    json!({"latitude": 17.385, "longitude": 78.487})
}

fn code(v: &Value) -> &str {
    assert_eq!(v["kind"], "error", "expected an error, got {v}");
    v["error"]["code"].as_str().unwrap()
}

#[test]
fn sidereal_without_an_ayanamsha_is_refused() {
    let r = run(
        json!({"op": "positions", "when": {"utc": "2000-01-01T12:00:00Z"}, "config": {"zodiac": "sidereal"}}),
    );
    assert_eq!(code(&r), "ESH-CONFIG");
    assert!(r["error"]["message"].as_str().unwrap().contains("never picks"));
}

#[test]
fn tropical_with_an_ayanamsha_is_refused() {
    let r = run(json!({"op": "positions", "when": {"utc": "2000-01-01T12:00:00Z"},
        "config": {"zodiac": "tropical", "ayanamsha": "lahiri"}}));
    assert_eq!(code(&r), "ESH-CONFIG");
}

#[test]
fn assume_defaults_is_recorded_as_an_assumption() {
    let r = run(
        json!({"op": "chart", "system": "vedic", "assume_defaults": true, "when": kolkata(), "place": hyd()}),
    );
    assert_eq!(r["kind"], "computed_chart");
    assert_eq!(r["calculation"]["ayanamsha"], "lahiri");
    let a = r["provenance"]["assumptions"].to_string();
    assert!(a.contains("defaulted to lahiri"), "{a}");
}

#[test]
fn vedic_without_ayanamsha_or_assume_is_refused() {
    let r = run(json!({"op": "chart", "system": "vedic", "when": kolkata(), "place": hyd()}));
    assert_eq!(code(&r), "ESH-CONFIG");
}

#[test]
fn local_time_without_a_zone_is_refused() {
    let r = run(json!({"op": "positions", "when": {"date": "2000-01-01", "time": "10:00"}}));
    assert_eq!(code(&r), "ESH-INPUT");
}

#[test]
fn ambiguous_and_missing_local_times_have_distinct_codes() {
    let amb = run(
        json!({"op": "positions", "when": {"date": "2024-11-03", "time": "01:30", "timezone": "America/New_York"}}),
    );
    assert_eq!(code(&amb), "ESH-TIME-AMBIGUOUS");
    let gap = run(
        json!({"op": "positions", "when": {"date": "2024-03-10", "time": "02:30", "timezone": "America/New_York"}}),
    );
    assert_eq!(code(&gap), "ESH-TIME-NONEXISTENT");
    let ok = run(
        json!({"op": "positions", "when": {"date": "2024-11-03", "time": "01:30", "timezone": "America/New_York", "fold": "latest"}}),
    );
    assert_eq!(ok["input"]["instant_utc"], "2024-11-03T06:30:00Z");
}

#[test]
fn unknown_birth_time_gives_intervals_and_no_houses() {
    let r = run(
        json!({"op": "chart", "system": "western", "when": {"date": "1992-05-28", "timezone": "Asia/Kolkata"},
        "place": hyd(), "config": {"zodiac": "tropical"}}),
    );
    assert_eq!(r["kind"], "computed_chart");
    assert_eq!(r["input"]["birth_time_quality"], "date_only");
    assert!(r["houses"].is_null(), "houses must not be invented");
    assert_eq!(r["warnings"][0]["code"], "ESH-TIME-UNCERTAIN");
    let moon = r["positions"]
        .as_array()
        .unwrap()
        .iter()
        .find(|p| p["id"] == "moon")
        .unwrap();
    let iv = moon["longitude_interval_deg"].as_array().unwrap();
    let width = (iv[1].as_f64().unwrap() - iv[0].as_f64().unwrap()).rem_euclid(360.0);
    assert!(
        (width - 13.2).abs() < 1.5,
        "the Moon moves about 13 degrees in a day, got {width}"
    );
}

#[test]
fn a_sign_that_could_change_inside_the_window_is_flagged_not_guessed() {
    // Moon at 28.8 degrees of Pisces at this birth; a +-12 h window crosses into Aries.
    let r = run(json!({"op": "chart", "system": "vedic", "assume_defaults": true,
        "when": {"date": "1992-05-28", "timezone": "Asia/Kolkata"}}));
    let a = r["derived_attributes"]
        .as_array()
        .unwrap()
        .iter()
        .find(|a| a["id"] == "vedic.moon.rashi")
        .unwrap();
    assert_eq!(a["value"]["stable_within_uncertainty"], false);
    assert_eq!(a["value"]["candidates"].as_array().unwrap().len(), 2);
}

#[test]
fn approximate_time_within_half_an_hour_keeps_houses() {
    let r = run(
        json!({"op": "chart", "system": "western", "when": {"date": "1992-05-28", "time": "20:05", "timezone": "Asia/Kolkata", "uncertainty_minutes": 5.0},
        "place": hyd(), "config": {"zodiac": "tropical"}}),
    );
    assert!(r["houses"].is_object());
    assert_eq!(r["input"]["birth_time_quality"], "approximate");
}

#[test]
fn placidus_at_the_polar_circle_is_a_latitude_error_not_a_guess() {
    let r = run(
        json!({"op": "chart", "system": "western", "when": {"utc": "2000-01-01T12:00:00Z"},
        "place": {"latitude": 75.0, "longitude": 10.0}, "config": {"zodiac": "tropical", "house_system": "placidus"}}),
    );
    assert_eq!(code(&r), "ESH-LATITUDE");
    let ok = run(
        json!({"op": "chart", "system": "western", "when": {"utc": "2000-01-01T12:00:00Z"},
        "place": {"latitude": 75.0, "longitude": 10.0}, "config": {"zodiac": "tropical", "house_system": "whole_sign"}}),
    );
    assert_eq!(ok["kind"], "computed_chart");
}

#[test]
fn out_of_range_instants_say_so() {
    let r = run(json!({"op": "positions", "when": {"utc": "1500-01-01T00:00:00Z"}}));
    assert_eq!(code(&r), "ESH-RANGE");
}

#[test]
fn spk_provider_without_a_kernel_is_a_config_error() {
    std::env::remove_var("ESHANA_SPK");
    let r = run(
        json!({"op": "positions", "when": {"utc": "2000-01-01T12:00:00Z"}, "config": {"provider": "spk"}}),
    );
    assert_eq!(code(&r), "ESH-CONFIG");
    let bad = run(
        json!({"op": "positions", "when": {"utc": "2000-01-01T12:00:00Z"}, "config": {"provider": "spk"}, "spk_path": "/no/such.bsp"}),
    );
    assert_eq!(code(&bad), "ESH-PROVIDER");
}

#[test]
fn bad_requests_are_input_errors_with_a_code() {
    let r: Value = serde_json::from_str(&Engine::new().execute_json("{not json")).unwrap();
    assert_eq!(code(&r), "ESH-INPUT");
    let r2 = run(json!({"op": "chart", "when": {"utc": "2000-01-01T12:00:00Z"}}));
    assert_eq!(code(&r2), "ESH-INPUT"); // no system
    let r3 = run(json!({"op": "positions", "when": {"utc": "2000-01-01T12:00:00Z"}, "surprise": 1}));
    assert_eq!(code(&r3), "ESH-INPUT"); // unknown field
}

#[test]
fn every_derived_attribute_names_its_rule_and_epistemic_layer() {
    let r = run(
        json!({"op": "chart", "system": "vedic", "assume_defaults": true, "when": kolkata(), "place": hyd(),
        "divisions": [9], "dasha": true}),
    );
    let d = r["derived_attributes"].as_array().unwrap();
    assert!(d.len() > 30);
    for a in d {
        assert!(a["rule_version"].as_str().unwrap().contains('@'), "{a}");
        assert!(a["tradition_id"].as_str().unwrap().len() > 2, "{a}");
        assert_eq!(a["epistemic"], "tradition_rule");
        assert!(!a["derived_from"].as_array().unwrap().is_empty(), "{a}");
    }
    for p in r["positions"].as_array().unwrap() {
        assert_eq!(p["epistemic"], "calculated");
    }
    assert_eq!(
        r["interpretations"].as_array().unwrap().len(),
        0,
        "the engine never emits interpretations itself"
    );
    assert!(r["provenance"]["rulesets"]
        .as_array()
        .unwrap()
        .iter()
        .any(|x| x == "vedic.parashari@0.3"));
    assert!(r["provenance"]["rulesets"]
        .as_array()
        .unwrap()
        .iter()
        .any(|x| x == "ayanamsha-lahiri@0.1"));
}

#[test]
fn tropical_and_sidereal_longitudes_are_both_reported_and_differ_by_the_ayanamsha() {
    let r = run(
        json!({"op": "positions", "when": {"utc": "2000-01-01T12:00:00Z"}, "config": {"zodiac": "sidereal", "ayanamsha": "lahiri"}}),
    );
    let sun = r["positions"]
        .as_array()
        .unwrap()
        .iter()
        .find(|p| p["id"] == "sun")
        .unwrap();
    let diff = (sun["tropical_longitude_deg"].as_f64().unwrap() - sun["longitude_deg"].as_f64().unwrap())
        .rem_euclid(360.0);
    assert!((diff - 23.853).abs() < 0.01, "{diff}");
}

#[test]
fn western_aspects_carry_orb_and_applying_state() {
    let r = run(
        json!({"op": "chart", "system": "western", "aspects": true, "when": {"utc": "2000-01-01T12:00:00Z"},
        "config": {"zodiac": "tropical"}}),
    );
    let asp: Vec<&Value> = r["derived_attributes"]
        .as_array()
        .unwrap()
        .iter()
        .filter(|a| a["id"].as_str().unwrap().starts_with("western.aspect."))
        .collect();
    assert!(!asp.is_empty());
    // At J2000 the Sun is at 280.4 and the Moon at 223.3: 57 degrees apart, a sextile within a 3 degree orb.
    let sm = asp
        .iter()
        .find(|a| a["id"] == "western.aspect.moon-sun")
        .expect("Moon-Sun aspect at J2000");
    assert_eq!(sm["value"]["aspect"], "sextile");
    assert!(sm["value"]["orb_deg"].as_f64().unwrap() < 4.0);
    for a in &asp {
        assert!(a["value"]["orb_deg"].as_f64().unwrap() >= 0.0);
        assert!(a["value"]["applying"].is_boolean());
    }
}

#[test]
fn human_design_requires_an_exact_time_and_solves_88_degrees() {
    let bad = run(json!({"op": "human_design", "when": {"date": "1992-05-28", "timezone": "Asia/Kolkata"}}));
    assert_eq!(code(&bad), "ESH-TIME-UNCERTAIN");
    let r = run(json!({"op": "human_design", "when": kolkata(), "place": hyd()}));
    assert_eq!(r["kind"], "human_design");
    let arc = r["calculation"]["design_arc_deg_achieved"].as_f64().unwrap();
    assert!((arc - 88.0).abs() < 1e-6, "{arc}");
    let days = r["calculation"]["design_offset_days"].as_f64().unwrap();
    assert!((85.0..=92.0).contains(&days), "88 degrees is not 88 days: {days}");
    let acts = r["positions"]["personality"]["activations"].as_array().unwrap();
    assert_eq!(acts.len(), 13);
    for a in acts {
        assert!((1..=64).contains(&a["gate"].as_u64().unwrap()));
        assert!((1..=6).contains(&a["line"].as_u64().unwrap()));
    }
    let earth = acts.iter().find(|a| a["body"] == "earth").unwrap();
    let sun = acts.iter().find(|a| a["body"] == "sun").unwrap();
    let d =
        (earth["longitude_deg"].as_f64().unwrap() - sun["longitude_deg"].as_f64().unwrap()).rem_euclid(360.0);
    assert!((d - 180.0).abs() < 1e-9);
    let bg = &r["derived_attributes"][0]["value"];
    assert!(bg["profile"].as_str().unwrap().contains('/'));
    assert!(r["provenance"]["assumptions"].to_string().contains("ADR-009"));
    let sid = run(
        json!({"op": "human_design", "when": kolkata(), "config": {"zodiac": "sidereal", "ayanamsha": "lahiri"}}),
    );
    assert_eq!(code(&sid), "ESH-CONFIG");
}

#[test]
fn numerology_end_to_end() {
    let r = run(
        json!({"op": "numerology", "name": "Ada Lovelace", "date_of_birth": "1815-12-10", "reference_year": 2026}),
    );
    assert_eq!(r["kind"], "numerology_analysis");
    let ids: Vec<&str> = r["derived_attributes"]
        .as_array()
        .unwrap()
        .iter()
        .map(|a| a["id"].as_str().unwrap())
        .collect();
    assert_eq!(
        ids,
        [
            "numerology.name",
            "numerology.life_path",
            "numerology.birth_day",
            "numerology.personal_year"
        ]
    );
    let bad = run(json!({"op": "numerology", "date_of_birth": "2023-02-29"}));
    assert_eq!(code(&bad), "ESH-INPUT");
    let none = run(json!({"op": "numerology"}));
    assert_eq!(code(&none), "ESH-INPUT");
    let chal = run(json!({"op": "numerology", "name": "Ada", "school": "chaldean"}));
    assert_eq!(chal["provenance"]["rulesets"][0], "numerology.chaldean@0.1");
}

#[test]
fn compare_explains_differences_as_configuration() {
    let r = run(
        json!({"op": "compare", "base": {"system": "vedic", "when": kolkata(), "place": hyd(),
            "config": {"zodiac": "sidereal", "ayanamsha": "lahiri"}},
        "a": {}, "b": {"ayanamsha": "fagan_bradley"}}),
    );
    assert_eq!(r["kind"], "method_comparison");
    assert_eq!(r["configuration_differences"], json!(["ayanamsha"]));
    assert!(r["summary"]["changes"].as_u64().unwrap() > 0);
    // Fagan-Bradley is about 0.9 degrees ahead of Lahiri: every longitude shifts by that.
    let first = &r["changes"]
        .as_array()
        .unwrap()
        .iter()
        .find(|c| c["kind"] == "position")
        .unwrap()["difference_deg"];
    assert!((first.as_f64().unwrap() + 0.883).abs() < 0.05, "{first}");
    assert!(r["note"].as_str().unwrap().contains("not software defects"));
}

#[test]
fn mean_versus_true_node_is_a_visible_difference() {
    let r = run(
        json!({"op": "compare", "base": {"system": "western", "when": {"utc": "2024-02-29T18:45:30Z"}, "config": {"zodiac": "tropical"}},
        "a": {"node_model": "mean"}, "b": {"node_model": "true"}}),
    );
    assert_eq!(r["configuration_differences"], json!(["node_model"]));
    let ids: Vec<String> = r["changes"]
        .as_array()
        .unwrap()
        .iter()
        .map(|c| c["kind"].as_str().unwrap().to_string())
        .collect();
    assert!(ids.iter().any(|k| k == "position_only_in_a") && ids.iter().any(|k| k == "position_only_in_b"));
}

#[test]
fn graph_exports_are_well_formed_and_never_claim_causation() {
    let base = json!({"system": "vedic", "assume_defaults": true, "when": kolkata(), "place": hyd(), "divisions": [9]});
    let g = run(json!({"op": "graph", "chart": base, "format": "json"}));
    assert_eq!(g["kind"], "symbolic_graph");
    let edges = g["edges"].as_array().unwrap();
    assert!(edges
        .iter()
        .all(|e| e["relation_class"] != "causal" && e["relation_class"] != "correlational"));
    assert!(edges
        .iter()
        .any(|e| e["kind"] == "classified_as" && e["relation_class"] == "traditional_correspondence"));
    assert!(edges
        .iter()
        .any(|e| e["kind"] == "calculated_from" && e["relation_class"] == "computational"));
    assert!(edges.iter().any(|e| e["kind"] == "cites"));
    let ids: std::collections::BTreeSet<&str> = g["nodes"]
        .as_array()
        .unwrap()
        .iter()
        .map(|n| n["id"].as_str().unwrap())
        .collect();
    for e in edges {
        assert!(
            ids.contains(e["from"].as_str().unwrap()) && ids.contains(e["to"].as_str().unwrap()),
            "dangling edge {e}"
        );
    }
    let m = run(json!({"op": "graph", "chart": base, "format": "mermaid"}));
    assert!(m["content"].as_str().unwrap().starts_with("flowchart LR"));
    let x = run(json!({"op": "graph", "chart": base, "format": "graphml"}));
    let xml = x["content"].as_str().unwrap();
    assert!(xml.contains("<graphml") && xml.contains("</graphml>"));
    let bad = run(json!({"op": "graph", "chart": base, "format": "visio"}));
    assert_eq!(code(&bad), "ESH-INPUT");
}

#[test]
fn identical_requests_give_identical_bytes() {
    let req = json!({"op": "chart", "system": "vedic", "assume_defaults": true, "when": kolkata(), "place": hyd(), "divisions": [1, 9, 10], "dasha": true}).to_string();
    let e = Engine::new();
    assert_eq!(e.execute_json(&req), e.execute_json(&req));
    assert_eq!(Engine::new().execute_json(&req), e.execute_json(&req));
}

#[test]
fn info_lists_every_error_code() {
    let r = run(json!({"op": "info"}));
    assert_eq!(
        r["error_codes"].as_array().unwrap().len(),
        eshana_core::EshanaError::catalog().len()
    );
    assert!(r["expansion"]
        .as_str()
        .unwrap()
        .starts_with("Extensible Spatiotemporal Hypersystem"));
}

/// Regression: whole-sign cusps were floored in the tropical zodiac before the ayanamsha was removed, so a
/// sidereal Ascendant early in Kanya produced houses starting in Simha. Sweep a day of Ascendants in both zodiacs.
#[test]
fn whole_sign_cusps_start_at_the_ascendant_sign_in_both_zodiacs() {
    for hour in 0..24 {
        for (system, zodiac, ayan) in [
            ("vedic", "sidereal", Some("lahiri")),
            ("western", "tropical", None),
        ] {
            let mut cfg = json!({"zodiac": zodiac, "house_system": "whole_sign"});
            if let Some(a) = ayan {
                cfg["ayanamsha"] = json!(a);
            }
            let r = run(
                json!({"op": "chart", "system": system, "when": {"utc": format!("1990-05-15T{hour:02}:10:00Z")},
                "place": {"latitude": 28.6139, "longitude": 77.209}, "config": cfg}),
            );
            let asc = r["houses"]["ascendant"]["longitude_deg"].as_f64().unwrap();
            let c0 = r["houses"]["cusps_deg"][0].as_f64().unwrap();
            assert_eq!(
                c0,
                (asc / 30.0).floor() * 30.0,
                "{zodiac} {hour}h: asc {asc} cusp1 {c0}"
            );
        }
    }
}

#[test]
fn south_node_carries_its_tropical_longitude() {
    let r = run(
        json!({"op": "chart", "system": "vedic", "when": {"utc": "1990-05-15T09:00:00Z"},
        "config": {"zodiac": "sidereal", "ayanamsha": "lahiri"}}),
    );
    let pos = r["positions"].as_array().unwrap();
    let get = |id: &str| pos.iter().find(|p| p["id"] == id).unwrap().clone();
    let (n, s) = (get("mean_node"), get("south_node"));
    let d = (s["tropical_longitude_deg"].as_f64().unwrap() - n["tropical_longitude_deg"].as_f64().unwrap())
        .rem_euclid(360.0);
    assert!((d - 180.0).abs() < 1e-9);
}

fn attr<'a>(r: &'a Value, id: &str) -> &'a Value {
    r["derived_attributes"]
        .as_array()
        .unwrap()
        .iter()
        .find(|a| a["id"] == id)
        .unwrap_or_else(|| panic!("no {id}"))
}

/// Drishti inside a varga follows the rāśi-chart rules on the varga's signs: every graha aspects the 7th sign from
/// where it sits in that varga (plus its special aspects), and the vargas reported are exactly those requested.
#[test]
fn varga_drishti_uses_the_varga_signs() {
    let r = run(
        json!({"op": "chart", "system": "vedic", "when": kolkata(), "place": hyd(),
        "config": {"zodiac": "sidereal", "ayanamsha": "lahiri", "house_system": "whole_sign", "node_model": "mean"},
        "divisions": [9, 10, 60], "features": ["drishti", "aspects"]}),
    );
    let vargas = attr(&r, "vedic.drishti.vargas")["value"]["vargas"]
        .as_array()
        .unwrap();
    let divs: Vec<u64> = vargas.iter().map(|v| v["division"].as_u64().unwrap()).collect();
    assert_eq!(divs, [9, 10, 60]);
    for v in vargas {
        let d = v["division"].as_u64().unwrap();
        for g in ["sun", "moon", "mars", "jupiter", "saturn"] {
            let sign = attr(&r, &format!("vedic.{g}.d{d}"))["value"]["index"]
                .as_u64()
                .unwrap();
            let seventh = v["graha"]
                .as_array()
                .unwrap()
                .iter()
                .find(|x| x["from"] == g && x["house_from_graha"] == 7)
                .unwrap();
            assert_eq!(seventh["sign"].as_u64().unwrap(), (sign + 6) % 12, "{g} in D{d}");
        }
        assert!(v["rashi"].as_array().is_some_and(|a| !a.is_empty()));
    }
    // sputa drishti: D1, D9 and every requested varga, each with houses from its own lagna
    let asp = &attr(&r, "vedic.aspects")["value"];
    assert_eq!(asp["divisions"], json!([1, 9, 10, 60]));
    for k in ["d1", "d9", "d10", "d60"] {
        assert!(asp[k].is_object(), "{k}");
        assert!(asp["houses"][k]["sun"]["lagna"].is_object(), "houses {k}");
    }
}

/// VED-06: gochara's combustion intervals are bounded by the vedic-core orb (Saturn 15°, Mercury 14° direct / 12°
/// retrograde), and each segment's house from the Moon is counted from the natal Moon's sign.
#[test]
fn gochara_combustion_is_bounded_by_the_pack_orb() {
    let r = run(
        json!({"op": "gochara", "natal": {"when": kolkata(), "place": hyd(), "config": {"ayanamsha": "lahiri"}},
        "start_utc": "2026-01-01T00:00:00Z", "end_utc": "2027-01-01T00:00:00Z", "bodies": ["saturn", "mercury"]}),
    );
    let moon_sign = r["calculation"]["natal_moon_sign"].as_u64().unwrap();
    let sep = |body: &str, utc: &str| -> f64 {
        let p = run(json!({"op": "positions", "when": {"utc": utc}, "bodies": [body, "sun"]}));
        let lon = |id: &str| {
            p["positions"]
                .as_array()
                .unwrap()
                .iter()
                .find(|x| x["id"] == id)
                .unwrap()["longitude_deg"]
                .as_f64()
                .unwrap()
        };
        eshana_core::angular_diff(lon(body), lon("sun")).abs()
    };
    for t in r["transits"].as_array().unwrap() {
        let body = t["body"].as_str().unwrap();
        for seg in t["segments"].as_array().unwrap() {
            let s = seg["sign"].as_u64().unwrap();
            assert_eq!(
                seg["house_from_moon"].as_u64().unwrap(),
                (s + 12 - moon_sign) % 12 + 1
            );
        }
        let list = t["combustion_intervals"].as_array().unwrap();
        assert!(!list.is_empty(), "{body} is combust at least once a year");
        for iv in list
            .iter()
            .filter(|i| i["clipped_start"] == false && i["clipped_end"] == false)
        {
            for edge in ["start_utc", "end_utc"] {
                let d = sep(body, iv[edge].as_str().unwrap());
                let ok = if body == "saturn" {
                    (d - 15.0).abs() < 0.01
                } else {
                    (d - 14.0).abs() < 0.01 || (d - 12.0).abs() < 0.01
                };
                assert!(ok, "{body} {edge} {}: separation {d:.4}°", iv[edge]);
            }
        }
    }
}

/// GRA-03 / GRA-04: SVG and draw.io exports draw every node; the CHITKALA document resolves every edge.
#[test]
fn graph_exports_svg_drawio_and_chitkala() {
    let chart =
        json!({"when": kolkata(), "place": hyd(), "system": "vedic", "config": {"ayanamsha": "lahiri"}});
    let nodes = run(json!({"op": "graph", "chart": chart, "format": "json"}))["nodes"]
        .as_array()
        .unwrap()
        .len();
    let svg = run(json!({"op": "graph", "chart": chart, "format": "svg"}))["content"]
        .as_str()
        .unwrap()
        .to_string();
    assert_eq!(svg.matches("<rect x=").count(), nodes, "a box per node");
    assert!(svg.starts_with("<svg") && svg.trim_end().ends_with("</svg>"));
    let drawio = run(json!({"op": "graph", "chart": chart, "format": "drawio"}))["content"]
        .as_str()
        .unwrap()
        .to_string();
    assert_eq!(drawio.matches("vertex=\"1\"").count(), nodes);
    let ck: serde_json::Value = serde_json::from_str(
        run(json!({"op": "graph", "chart": chart, "format": "chitkala"}))["content"]
            .as_str()
            .unwrap(),
    )
    .unwrap();
    let ids: Vec<&str> = ck["nodes"]
        .as_array()
        .unwrap()
        .iter()
        .map(|n| n["id"].as_str().unwrap())
        .collect();
    assert_eq!(ids.len(), nodes);
    for e in ck["edges"].as_array().unwrap() {
        assert!(ids.contains(&e["from"].as_str().unwrap()) && ids.contains(&e["to"].as_str().unwrap()));
    }
    for k in ["metadata", "universes", "nodes", "edges", "sources"] {
        assert!(ck.get(k).is_some(), "{k}");
    }
}

/// HD-04: a whole chart against an independent computation. The reference is the worked chart of the Human Design
/// Atlas study notes, made with the Swiss Ephemeris 2.10.03 (Moshier, apparent geocentric longitudes of date, true
/// node, UT): 1 January 2000, 12:00 UTC. All 26 gate.line entries, the design instant (to within 10 s), the four
/// channels, the two islands and the derived attributes are compared.
#[test]
fn human_design_agrees_with_an_independent_reference_chart() {
    let r = run(json!({"op": "human_design", "when": {"utc": "2000-01-01T12:00:00Z"}}));
    let want = [
        ("sun", "48.4", "38.1"),
        ("earth", "21.4", "39.1"),
        ("north_node", "33.4", "31.3"),
        ("south_node", "19.4", "41.3"),
        ("moon", "59.2", "1.1"),
        ("mercury", "50.6", "10.4"),
        ("venus", "29.5", "34.2"),
        ("mars", "26.6", "30.4"),
        ("jupiter", "27.1", "42.5"),
        ("saturn", "2.3", "24.3"),
        ("uranus", "19.6", "13.2"),
        ("neptune", "60.6", "41.2"),
        ("pluto", "9.3", "5.1"),
    ];
    let at = |side: &str, body: &str| -> String {
        let a = r["positions"][side]["activations"]
            .as_array()
            .unwrap()
            .iter()
            .find(|a| a["body"] == body)
            .unwrap();
        format!("{}.{}", a["gate"], a["line"])
    };
    for (body, design, personality) in want {
        assert_eq!(at("design", body), design, "design {body}");
        assert_eq!(at("personality", body), personality, "personality {body}");
    }
    let design_jd = r["positions"]["design"]["jd_ut"].as_f64().unwrap();
    assert!(
        (design_jd - 2_451_457.575_611).abs() * 86_400.0 < 10.0,
        "design instant {design_jd}"
    );
    let bg = &r["derived_attributes"][0]["value"];
    assert_eq!(bg["channels"], json!(["10-34", "13-33", "27-50", "30-41"]));
    assert_eq!(bg["type"], "manifesting_generator");
    assert_eq!(bg["authority"], "emotional");
    assert_eq!(bg["definition"], "split");
    assert_eq!(bg["profile"], "1/4");
    assert_eq!(bg["active_gates"].as_array().unwrap().len(), 24);
    let flow = r["derived_attributes"]
        .as_array()
        .unwrap()
        .iter()
        .find(|a| a["id"] == "human_design.flow")
        .unwrap();
    assert_eq!(flow["rule_version"], "human_design.flow@0.1");
    let f = &flow["value"];
    assert_eq!(
        f["islands"][0]["centers"],
        json!(["throat", "g", "spleen", "sacral"])
    );
    assert_eq!(f["islands"][1]["centers"], json!(["solar_plexus", "root"]));
    let state = |id: &str| {
        f["centers"]
            .as_array()
            .unwrap()
            .iter()
            .find(|c| c["id"] == id)
            .unwrap()["state"]
            .clone()
    };
    assert_eq!(state("head"), "open");
    assert_eq!(state("ajna"), "undefined");
    assert_eq!(state("heart"), "undefined");
    // the Root's hanging 60 meets a transiting 3 and the two islands join
    assert!(f["bridges"]
        .as_array()
        .unwrap()
        .iter()
        .any(|b| b["gate"] == 3 && b["id"] == "3-60"));
    let sacral = f["motor_routes"]
        .as_array()
        .unwrap()
        .iter()
        .find(|m| m["motor"] == "sacral")
        .unwrap();
    assert_eq!(sacral["centers"], json!(["sacral", "g", "throat"]));
}

#[test]
fn human_design_overlay_needs_one_overlay_and_an_exact_instant() {
    let base = json!({"when": {"utc": "2000-01-01T12:00:00Z"}});
    let none = run(json!({"op": "human_design_overlay", "base": base}));
    assert_eq!(code(&none), "ESH-INPUT");
    let both = run(
        json!({"op": "human_design_overlay", "base": base, "other": {"when": kolkata()},
        "transit": {"utc": "2000-01-14T00:00:00Z"}}),
    );
    assert_eq!(code(&both), "ESH-INPUT");
    let vague = run(json!({"op": "human_design_overlay", "base": base,
        "transit": {"date": "2000-01-14", "timezone": "UTC"}}));
    assert_eq!(code(&vague), "ESH-TIME-UNCERTAIN");
    let unknown_birth = run(json!({"op": "human_design_overlay", "base": base,
        "other": {"when": {"date": "1992-05-28", "timezone": "Asia/Kolkata"}}}));
    assert_eq!(code(&unknown_birth), "ESH-TIME-UNCERTAIN");
}

#[test]
fn human_design_overlays_complete_channels_across_charts() {
    let base = json!({"when": {"utc": "2000-01-01T12:00:00Z"}});
    // a chart laid over itself: every channel is shared whole, nothing new is defined
    let same = run(json!({"op": "human_design_overlay", "base": base, "other": base}));
    assert_eq!(same["kind"], "human_design_overlay");
    assert_eq!(same["mode"], "connection");
    let v = &same["derived_attributes"][0]["value"];
    assert_eq!(v["categories"]["companionship"], 4);
    assert_eq!(v["composite"]["channels"], v["a"]["channels"]);
    // the sky of the birth instant over the chart: the personality side again, so no channel needs the transit
    let now =
        run(json!({"op": "human_design_overlay", "base": base, "transit": {"utc": "2000-01-01T12:00:00Z"}}));
    let v = &now["derived_attributes"][0]["value"];
    assert_eq!(v["mode"], "transit");
    assert_eq!(v["categories"]["transit_completes"], 0);
    assert_eq!(
        now["positions"]["transit"]["activations"]
            .as_array()
            .unwrap()
            .len(),
        13
    );
    // sweep the Moon through a day in January 2000: gate 3 arrives, completes 3-60 and joins the two islands
    let mut joined = false;
    for hour in 0..48 {
        let utc = format!("2000-01-{:02}T{:02}:00:00Z", 14 + hour / 24, hour % 24);
        let t = run(json!({"op": "human_design_overlay", "base": base, "transit": {"utc": utc}}));
        let v = &t["derived_attributes"][0]["value"];
        if v["channels"].as_array().unwrap().iter().any(|c| {
            c["id"] == "3-60"
                && c["category"] == "transit_completes"
                && c["transit_bodies"][0]["bodies"] == json!(["moon"])
        }) {
            // the Root and the Sacral were on different islands; the sky may add an island of its own elsewhere
            assert_eq!(v["islands_joined"], true);
            assert_eq!(v["natal"]["definition"], "split");
            let with_root = v["composite"]["islands"]
                .as_array()
                .unwrap()
                .iter()
                .find(|i| i.as_array().unwrap().contains(&json!("root")))
                .unwrap();
            assert!(with_root.as_array().unwrap().contains(&json!("sacral")));
            joined = true;
        }
    }
    assert!(joined, "the Moon did not pass gate 3 on 14 or 15 January 2000");
}

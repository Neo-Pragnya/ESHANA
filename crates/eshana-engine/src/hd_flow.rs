//! Human Design structure analysis, rule pack `human_design.flow@0.1`.
//!
//! Everything here is a graph fact about a set of active gates. For one chart: which centres are defined, undefined
//! (a gate but no completed channel) or open (no gate), how the defined centres group into islands, which single
//! missing gate would complete a channel and what that would change, how a motor reaches the Throat, which circuit
//! each completed channel belongs to, and which layer (Personality, Design or both) supplies each gate. Two gate
//! sets can be overlaid: a second person (a connection chart) or the sky at an instant (a transit).
//!
//! The circuit families follow the published training index (nine Knowing, two Centering, four Integration, seven
//! Understanding, seven Sensing, five Ego and two Defense channels). No reading of any of it is produced.

use crate::hd::{center_of, CENTERS, CHANNELS};
use serde_json::{json, Value};
use std::collections::{BTreeMap, BTreeSet, VecDeque};

/// Rule pack id and version.
pub const RULESET: &str = "human_design.flow@0.1";

/// Circuit of each channel, in [`CHANNELS`] order (a test keeps the two lists in step).
pub const CIRCUIT_OF: [((u8, u8), &str); 36] = [
    ((1, 8), "knowing"),
    ((2, 14), "knowing"),
    ((3, 60), "knowing"),
    ((4, 63), "understanding"),
    ((5, 15), "understanding"),
    ((6, 59), "defense"),
    ((7, 31), "understanding"),
    ((9, 52), "understanding"),
    ((10, 20), "integration"),
    ((10, 34), "centering"),
    ((10, 57), "integration"),
    ((11, 56), "sensing"),
    ((12, 22), "knowing"),
    ((13, 33), "sensing"),
    ((16, 48), "understanding"),
    ((17, 62), "understanding"),
    ((18, 58), "understanding"),
    ((19, 49), "ego"),
    ((20, 34), "integration"),
    ((20, 57), "knowing"),
    ((21, 45), "ego"),
    ((23, 43), "knowing"),
    ((24, 61), "knowing"),
    ((25, 51), "centering"),
    ((26, 44), "ego"),
    ((27, 50), "defense"),
    ((28, 38), "knowing"),
    ((29, 46), "sensing"),
    ((30, 41), "sensing"),
    ((32, 54), "ego"),
    ((34, 57), "integration"),
    ((35, 36), "sensing"),
    ((37, 40), "ego"),
    ((39, 55), "knowing"),
    ((42, 53), "sensing"),
    ((47, 64), "sensing"),
];

/// The seven circuits with their group, in reading order.
pub const CIRCUITS: [(&str, &str); 7] = [
    ("knowing", "individual"),
    ("centering", "individual"),
    ("integration", "integration"),
    ("understanding", "collective"),
    ("sensing", "collective"),
    ("ego", "tribal"),
    ("defense", "tribal"),
];

/// What each centre does in the graph: `pressure`, `awareness`, `motor`, `identity`, `expression`.
pub const ROLES: [(&str, &[&str]); 9] = [
    ("head", &["pressure"]),
    ("ajna", &["awareness"]),
    ("throat", &["expression"]),
    ("g", &["identity"]),
    ("heart", &["motor"]),
    ("spleen", &["awareness"]),
    ("solar_plexus", &["motor", "awareness"]),
    ("sacral", &["motor"]),
    ("root", &["pressure", "motor"]),
];

/// Channel id as the engine prints it: `a-b` with the lower gate first.
#[must_use]
pub fn channel_id(a: u8, b: u8) -> String {
    format!("{}-{}", a.min(b), a.max(b))
}

/// Circuit of a channel (`knowing`, `centering`, `integration`, `understanding`, `sensing`, `ego`, `defense`).
#[must_use]
pub fn circuit_of(a: u8, b: u8) -> &'static str {
    let k = (a.min(b), a.max(b));
    CIRCUIT_OF.iter().find(|c| c.0 == k).map_or("?", |c| c.1)
}

/// Group of a circuit (`individual`, `integration`, `collective`, `tribal`).
#[must_use]
pub fn group_of(circuit: &str) -> &'static str {
    CIRCUITS.iter().find(|c| c.0 == circuit).map_or("?", |c| c.1)
}

/// Gates that complete a channel with `gate`.
#[must_use]
pub fn partners(gate: u8) -> Vec<u8> {
    CHANNELS
        .iter()
        .filter_map(|&(a, b)| {
            if a == gate {
                Some(b)
            } else if b == gate {
                Some(a)
            } else {
                None
            }
        })
        .collect()
}

fn roles_of(center: &str) -> &'static [&'static str] {
    ROLES.iter().find(|r| r.0 == center).map_or(&[], |r| r.1)
}

fn definition_name(islands: usize) -> &'static str {
    match islands {
        0 => "none",
        1 => "single",
        2 => "split",
        3 => "triple_split",
        _ => "quadruple_split",
    }
}

/// The defined part of a gate set as a graph of centres joined by completed channels.
struct Graph {
    gates: BTreeSet<u8>,
    channels: Vec<(u8, u8)>,
    /// Island number (from 1, in head-to-root order of each island's first centre) of every defined centre.
    island: BTreeMap<&'static str, usize>,
    islands: Vec<Vec<&'static str>>,
}

impl Graph {
    fn new(gates: &BTreeSet<u8>) -> Self {
        let channels: Vec<(u8, u8)> = CHANNELS
            .iter()
            .copied()
            .filter(|(a, b)| gates.contains(a) && gates.contains(b))
            .collect();
        let mut adj: BTreeMap<&'static str, BTreeSet<&'static str>> = BTreeMap::new();
        for (a, b) in &channels {
            adj.entry(center_of(*a)).or_default().insert(center_of(*b));
            adj.entry(center_of(*b)).or_default().insert(center_of(*a));
        }
        let mut island: BTreeMap<&'static str, usize> = BTreeMap::new();
        let mut islands: Vec<Vec<&'static str>> = vec![];
        for (c, _) in CENTERS {
            if !adj.contains_key(c) || island.contains_key(c) {
                continue;
            }
            let n = islands.len() + 1;
            let mut stack = vec![c];
            while let Some(x) = stack.pop() {
                if island.insert(x, n).is_none() {
                    stack.extend(adj.get(x).into_iter().flatten().copied());
                }
            }
            islands.push(
                CENTERS
                    .iter()
                    .map(|k| k.0)
                    .filter(|k| island.get(k) == Some(&n))
                    .collect(),
            );
        }
        Self {
            gates: gates.clone(),
            channels,
            island,
            islands,
        }
    }

    fn defined(&self, c: &str) -> bool {
        self.island.contains_key(c)
    }

    fn state(&self, c: &str) -> &'static str {
        if self.defined(c) {
            "defined"
        } else if CENTERS
            .iter()
            .find(|k| k.0 == c)
            .is_some_and(|k| k.1.iter().any(|g| self.gates.contains(g)))
        {
            "undefined"
        } else {
            "open"
        }
    }

    /// In a completed channel?
    fn connected(&self, gate: u8) -> bool {
        self.channels.iter().any(|&(a, b)| a == gate || b == gate)
    }

    /// What adding the one missing gate of the channel `have`–`missing` would change.
    fn effect(&self, have: u8, missing: u8) -> (&'static str, Vec<usize>) {
        let (ia, ib) = (
            self.island.get(center_of(have)).copied(),
            self.island.get(center_of(missing)).copied(),
        );
        match (ia, ib) {
            (Some(x), Some(y)) if x != y => ("joins_islands", vec![x.min(y), x.max(y)]),
            (Some(x), Some(_)) => ("adds_channel", vec![x]),
            (Some(x), None) | (None, Some(x)) => ("extends_island", vec![x]),
            (None, None) => ("new_island", vec![]),
        }
    }

    fn summary(&self) -> Value {
        let ids: Vec<&str> = CENTERS.iter().map(|c| c.0).collect();
        json!({
            "active_gates": self.gates.iter().collect::<Vec<_>>(),
            "channels": self.channels.iter().map(|&(a, b)| channel_id(a, b)).collect::<Vec<_>>(),
            "defined_centers": ids.iter().filter(|c| self.defined(c)).collect::<Vec<_>>(),
            "undefined_centers": ids.iter().filter(|c| self.state(c) == "undefined").collect::<Vec<_>>(),
            "open_centers": ids.iter().filter(|c| self.state(c) == "open").collect::<Vec<_>>(),
            "definition": definition_name(self.islands.len()),
            "islands": self.islands,
        })
    }
}

fn channel_json(a: u8, b: u8) -> Value {
    let (a, b) = (a.min(b), a.max(b));
    let circuit = circuit_of(a, b);
    json!({"id": channel_id(a, b), "gates": [a, b], "centers": [center_of(a), center_of(b)],
           "circuit": circuit, "group": group_of(circuit)})
}

/// The fixed structure every chart is read against: the wheel, the nine centres with their gates and roles, the 36
/// channels with their circuits. Published in the `info` envelope so a caller never keeps its own copy.
#[must_use]
pub fn structure() -> Value {
    json!({
        "ruleset": RULESET,
        "wheel_start_deg": crate::hd::WHEEL_START_DEG,
        "wheel": crate::hd::WHEEL.to_vec(),
        "centers": CENTERS.iter().map(|(c, gates)| json!({"id": c, "gates": gates, "roles": roles_of(c)})).collect::<Vec<_>>(),
        "channels": CHANNELS.iter().map(|&(a, b)| channel_json(a, b)).collect::<Vec<_>>(),
        "circuits": CIRCUITS.iter().map(|(c, g)| json!({"id": c, "group": g})).collect::<Vec<_>>(),
    })
}

fn layer(gate: u8, personality: &BTreeSet<u8>, design: &BTreeSet<u8>) -> &'static str {
    match (personality.contains(&gate), design.contains(&gate)) {
        (true, true) => "both",
        (true, false) => "personality",
        (false, true) => "design",
        (false, false) => "none",
    }
}

/// The structure of one chart: centres, channels, islands, openings, motor routes, circuits and layers.
#[must_use]
#[allow(clippy::too_many_lines)]
pub fn flow(personality: &BTreeSet<u8>, design: &BTreeSet<u8>) -> Value {
    let gates: BTreeSet<u8> = personality.union(design).copied().collect();
    let g = Graph::new(&gates);

    let centers: Vec<Value> = CENTERS
        .iter()
        .map(|(c, all)| {
            let active: Vec<Value> = all
                .iter()
                .filter(|x| gates.contains(x))
                .map(|&x| json!({"gate": x, "layer": layer(x, personality, design), "hanging": !g.connected(x)}))
                .collect();
            json!({"id": c, "roles": roles_of(c), "state": g.state(c), "island": g.island.get(c),
                   "gates": active, "gate_count": all.len()})
        })
        .collect();

    let channels: Vec<Value> = g
        .channels
        .iter()
        .map(|&(a, b)| {
            let (in_p, in_d) = (
                personality.contains(&a) && personality.contains(&b),
                design.contains(&a) && design.contains(&b),
            );
            let mut v = channel_json(a, b);
            v["layers"] = json!([layer(a, personality, design), layer(b, personality, design)]);
            v["composition"] = json!(match (in_p, in_d) {
                (true, true) => "both",
                (true, false) => "personality",
                (false, true) => "design",
                (false, false) => "mixed",
            });
            v["island"] = json!(g.island.get(center_of(a)));
            v
        })
        .collect();

    // Every channel that one more gate would complete, and what that would change.
    let mut openings: Vec<Value> = vec![];
    for &have in &gates {
        for missing in partners(have) {
            if gates.contains(&missing) {
                continue;
            }
            let (effect, islands) = g.effect(have, missing);
            let mut v = channel_json(have, missing);
            v["gate"] = json!(missing);
            v["center"] = json!(center_of(missing));
            v["from_gate"] = json!(have);
            v["from_center"] = json!(center_of(have));
            v["effect"] = json!(effect);
            v["islands"] = json!(islands);
            openings.push(v);
        }
    }
    openings.sort_by_key(|v| {
        (
            v["gate"].as_u64().unwrap_or(0),
            v["from_gate"].as_u64().unwrap_or(0),
        )
    });
    let hanging: Vec<Value> = gates
        .iter()
        .filter(|x| !g.connected(**x))
        .map(|&x| {
            json!({"gate": x, "center": center_of(x), "center_state": g.state(center_of(x)),
                   "layer": layer(x, personality, design), "partners": partners(x)})
        })
        .collect();
    let bridges: Vec<Value> = openings
        .iter()
        .filter(|o| o["effect"] == "joins_islands")
        .cloned()
        .collect();

    // Shortest route of completed channels from each defined motor to the Throat.
    let mut adj: BTreeMap<&str, BTreeSet<&str>> = BTreeMap::new();
    for &(a, b) in &g.channels {
        adj.entry(center_of(a)).or_default().insert(center_of(b));
        adj.entry(center_of(b)).or_default().insert(center_of(a));
    }
    let between = |x: &str, y: &str| -> Vec<String> {
        g.channels
            .iter()
            .filter(|&&(a, b)| {
                (center_of(a) == x && center_of(b) == y) || (center_of(a) == y && center_of(b) == x)
            })
            .map(|&(a, b)| channel_id(a, b))
            .collect()
    };
    let motor_routes: Vec<Value> = ROLES
        .iter()
        .filter(|(c, r)| r.contains(&"motor") && g.defined(c))
        .map(|(motor, _)| {
            let mut prev: BTreeMap<&str, &str> = BTreeMap::new();
            let mut queue: VecDeque<&str> = VecDeque::from([*motor]);
            let mut seen: BTreeSet<&str> = BTreeSet::from([*motor]);
            while let Some(x) = queue.pop_front() {
                if x == "throat" {
                    break;
                }
                for &n in adj.get(x).into_iter().flatten() {
                    if seen.insert(n) {
                        prev.insert(n, x);
                        queue.push_back(n);
                    }
                }
            }
            if !seen.contains("throat") {
                return json!({"motor": motor, "reaches_throat": false, "centers": [motor], "hops": []});
            }
            let mut path = vec!["throat"];
            while let Some(p) = prev.get(path[path.len() - 1]) {
                path.push(*p);
            }
            path.reverse();
            let hops: Vec<Value> = path
                .windows(2)
                .map(|w| json!({"from": w[0], "to": w[1], "channels": between(w[0], w[1])}))
                .collect();
            json!({"motor": motor, "reaches_throat": true, "centers": path, "hops": hops})
        })
        .collect();

    let mut by_circuit: BTreeMap<&str, usize> = CIRCUITS.iter().map(|c| (c.0, 0)).collect();
    let mut by_group: BTreeMap<&str, usize> = CIRCUITS.iter().map(|c| (c.1, 0)).collect();
    for &(a, b) in &g.channels {
        let c = circuit_of(a, b);
        *by_circuit.entry(c).or_default() += 1;
        *by_group.entry(group_of(c)).or_default() += 1;
    }
    let count = |want: &str| {
        gates
            .iter()
            .filter(|x| layer(**x, personality, design) == want)
            .count()
    };

    json!({
        "centers": centers,
        "channels": channels,
        "islands": g.islands.iter().enumerate().map(|(i, cs)| json!({
            "id": i + 1, "centers": cs,
            "channels": g.channels.iter().filter(|c| g.island.get(center_of(c.0)) == Some(&(i + 1)))
                .map(|&(a, b)| channel_id(a, b)).collect::<Vec<_>>(),
        })).collect::<Vec<_>>(),
        "definition": definition_name(g.islands.len()),
        "hanging_gates": hanging,
        "openings": openings,
        "bridges": bridges,
        "motor_routes": motor_routes,
        "circuits": {"by_circuit": by_circuit, "by_group": by_group},
        "layers": {"personality_only": count("personality"), "design_only": count("design"), "both": count("both")},
    })
}

/// Two people overlaid: every channel their gates complete together, and how the two ends are shared.
///
/// `companionship`: each has the whole channel. `dominance`: one has the whole channel, the other neither gate.
/// `compromise`: one has the whole channel, the other one gate of it. `electromagnetic`: each has one end.
#[must_use]
pub fn overlay_connection(a: &BTreeSet<u8>, b: &BTreeSet<u8>) -> Value {
    let union: BTreeSet<u8> = a.union(b).copied().collect();
    let (ga, gb, gu) = (Graph::new(a), Graph::new(b), Graph::new(&union));
    let mut counts: BTreeMap<&str, usize> = ["companionship", "dominance", "compromise", "electromagnetic"]
        .into_iter()
        .map(|k| (k, 0))
        .collect();
    let channels: Vec<Value> = gu
        .channels
        .iter()
        .map(|&(x, y)| {
            let has = |s: &BTreeSet<u8>| [x, y].into_iter().filter(|k| s.contains(k)).collect::<Vec<u8>>();
            let (ha, hb) = (has(a), has(b));
            let (category, holder) = match (ha.len(), hb.len()) {
                (2, 2) => ("companionship", None),
                (2, 0) => ("dominance", Some("a")),
                (0, 2) => ("dominance", Some("b")),
                (2, 1) => ("compromise", Some("a")),
                (1, 2) => ("compromise", Some("b")),
                _ => ("electromagnetic", None),
            };
            *counts.entry(category).or_default() += 1;
            let mut v = channel_json(x, y);
            v["category"] = json!(category);
            v["holder"] = json!(holder);
            v["a_gates"] = json!(ha);
            v["b_gates"] = json!(hb);
            v
        })
        .collect();
    let centers: Vec<Value> = CENTERS
        .iter()
        .map(|(c, _)| {
            let by = match (ga.defined(c), gb.defined(c), gu.defined(c)) {
                (true, true, _) => "both",
                (true, false, _) => "a",
                (false, true, _) => "b",
                (false, false, true) => "connection",
                (false, false, false) => "none",
            };
            json!({"id": c, "state": gu.state(c), "defined_by": by})
        })
        .collect();
    json!({
        "mode": "connection",
        "a": ga.summary(), "b": gb.summary(), "composite": gu.summary(),
        "channels": channels, "centers": centers, "categories": counts,
    })
}

/// A chart with the sky of an instant laid over it. `bodies` names the transiting bodies at each transit gate.
///
/// A channel is `natal` when the chart completes it alone, `transit` when the sky alone does, and
/// `transit_completes` when one end is natal and the other is in the sky.
/// `islands_joined` says whether two natal islands end up on one island of the overlay.
#[must_use]
pub fn overlay_transit(
    natal: &BTreeSet<u8>,
    transit: &BTreeSet<u8>,
    bodies: &BTreeMap<u8, Vec<String>>,
) -> Value {
    let union: BTreeSet<u8> = natal.union(transit).copied().collect();
    let (gn, gt, gu) = (Graph::new(natal), Graph::new(transit), Graph::new(&union));
    let mut counts: BTreeMap<&str, usize> = ["natal", "transit", "transit_completes"]
        .into_iter()
        .map(|k| (k, 0))
        .collect();
    let channels: Vec<Value> = gu
        .channels
        .iter()
        .map(|&(x, y)| {
            let in_n = natal.contains(&x) && natal.contains(&y);
            let in_t = transit.contains(&x) && transit.contains(&y);
            let category = if in_n {
                "natal"
            } else if in_t {
                "transit"
            } else {
                "transit_completes"
            };
            *counts.entry(category).or_default() += 1;
            let tg: Vec<u8> = [x, y].into_iter().filter(|k| transit.contains(k)).collect();
            let mut v = channel_json(x, y);
            v["category"] = json!(category);
            v["natal_gates"] = json!([x, y]
                .into_iter()
                .filter(|k| natal.contains(k))
                .collect::<Vec<u8>>());
            v["transit_bodies"] = json!(tg
                .iter()
                .map(|k| json!({"gate": k, "bodies": bodies.get(k).cloned().unwrap_or_default()}))
                .collect::<Vec<_>>());
            v["transit_gates"] = json!(tg);
            v
        })
        .collect();
    let centers: Vec<Value> = CENTERS
        .iter()
        .map(|(c, _)| {
            let by = match (gn.defined(c), gu.defined(c)) {
                (true, _) => "natal",
                (false, true) => "transit",
                (false, false) => "none",
            };
            json!({"id": c, "state": gu.state(c), "defined_by": by})
        })
        .collect();
    // two centres on different natal islands that the overlay puts on one
    let islands_joined = gn.island.iter().any(|(c1, i1)| {
        gn.island
            .iter()
            .any(|(c2, i2)| i1 != i2 && gu.island.get(c1) == gu.island.get(c2))
    });
    json!({
        "mode": "transit",
        "natal": gn.summary(), "transit": gt.summary(), "composite": gu.summary(),
        "channels": channels, "centers": centers, "categories": counts,
        "islands_joined": islands_joined,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn set(v: &[u8]) -> BTreeSet<u8> {
        v.iter().copied().collect()
    }

    #[test]
    fn every_channel_has_a_circuit_in_the_published_counts() {
        assert_eq!(
            CIRCUIT_OF.iter().map(|c| c.0).collect::<Vec<_>>(),
            CHANNELS.to_vec()
        );
        let n = |want: &str| CIRCUIT_OF.iter().filter(|c| c.1 == want).count();
        assert_eq!(
            CIRCUITS.iter().map(|c| n(c.0)).collect::<Vec<_>>(),
            [9, 2, 4, 7, 7, 5, 2]
        );
        assert!(CIRCUIT_OF.iter().all(|c| group_of(c.1) != "?"));
    }

    #[test]
    fn the_published_structure_is_whole() {
        let v = structure();
        assert_eq!(v["wheel"].as_array().unwrap().len(), 64);
        assert_eq!(v["channels"].as_array().unwrap().len(), 36);
        assert_eq!(v["channels"][0]["id"], "1-8");
        let gates: usize = v["centers"]
            .as_array()
            .unwrap()
            .iter()
            .map(|c| c["gates"].as_array().unwrap().len())
            .sum();
        assert_eq!(gates, 64);
        assert_eq!(v["circuits"].as_array().unwrap().len(), 7);
    }

    #[test]
    fn integration_gates_pair_in_every_way() {
        // 10, 20, 34 and 57: all six pairs are channels; four are Integration, 10-34 Centering, 20-57 Knowing.
        let g = [10u8, 20, 34, 57];
        let mut n = BTreeMap::new();
        for (i, a) in g.iter().enumerate() {
            for b in &g[i + 1..] {
                assert!(partners(*a).contains(b));
                *n.entry(circuit_of(*a, *b)).or_insert(0) += 1;
            }
        }
        assert_eq!(n["integration"], 4);
        assert_eq!((n["centering"], n["knowing"]), (1, 1));
    }

    #[test]
    fn roles_cover_the_nine_centres_with_four_motors() {
        assert_eq!(
            ROLES.iter().map(|r| r.0).collect::<Vec<_>>(),
            CENTERS.iter().map(|c| c.0).collect::<Vec<_>>()
        );
        assert_eq!(ROLES.iter().filter(|r| r.1.contains(&"motor")).count(), 4);
        assert_eq!(ROLES.iter().filter(|r| r.1.contains(&"pressure")).count(), 2);
        assert_eq!(ROLES.iter().filter(|r| r.1.contains(&"awareness")).count(), 3);
    }

    #[test]
    fn split_and_its_one_gate_bridge() {
        // 17-62 (Ajna-Throat) and 9-52 (Sacral-Root) are two islands; with 34 present, 20 alone joins them.
        let f = flow(&set(&[17, 62, 52, 9, 34]), &set(&[]));
        assert_eq!(f["definition"], "split");
        assert_eq!(f["islands"].as_array().unwrap().len(), 2);
        let bridges = f["bridges"].as_array().unwrap();
        assert!(bridges
            .iter()
            .any(|b| b["gate"] == 20 && b["id"] == "20-34" && b["islands"] == json!([1, 2])));
        // Without 34 there is no one-gate bridge: both gates of 20-34 are missing.
        let f = flow(&set(&[17, 62, 52, 9]), &set(&[]));
        assert!(f["bridges"].as_array().unwrap().is_empty());
        // Adding the bridge makes one island.
        let f = flow(&set(&[17, 62, 52, 9, 34, 20]), &set(&[]));
        assert_eq!(f["definition"], "single");
    }

    #[test]
    fn centre_states_distinguish_open_from_undefined() {
        let f = flow(&set(&[5, 15, 24]), &set(&[]));
        let state = |id: &str| {
            f["centers"]
                .as_array()
                .unwrap()
                .iter()
                .find(|c| c["id"] == id)
                .unwrap()["state"]
                .clone()
        };
        assert_eq!(state("sacral"), "defined");
        assert_eq!(state("g"), "defined");
        assert_eq!(state("ajna"), "undefined");
        assert_eq!(state("head"), "open");
        let hanging = f["hanging_gates"].as_array().unwrap();
        assert_eq!(hanging.len(), 1);
        assert_eq!(hanging[0]["gate"], 24);
        assert_eq!(hanging[0]["partners"], json!([61]));
    }

    #[test]
    fn motor_route_follows_completed_channels_to_the_throat() {
        // Sacral -> G (10-34) -> Throat (13-33): two hops.
        let f = flow(&set(&[34, 10, 13]), &set(&[33]));
        let r = &f["motor_routes"][0];
        assert_eq!(r["motor"], "sacral");
        assert_eq!(r["reaches_throat"], true);
        assert_eq!(r["centers"], json!(["sacral", "g", "throat"]));
        assert_eq!(r["hops"][1]["channels"], json!(["13-33"]));
        // A motor on another island does not reach it.
        let f = flow(&set(&[34, 10, 13, 33, 41, 30]), &set(&[]));
        let routes = f["motor_routes"].as_array().unwrap();
        let of = |m: &str| routes.iter().find(|r| r["motor"] == m).unwrap();
        assert_eq!(of("root")["reaches_throat"], false);
        assert_eq!(of("solar_plexus")["reaches_throat"], false);
        assert_eq!(of("sacral")["reaches_throat"], true);
    }

    #[test]
    fn channel_composition_names_the_layers() {
        let f = flow(&set(&[13, 34, 10]), &set(&[33, 34, 10]));
        let ch = |id: &str| {
            f["channels"]
                .as_array()
                .unwrap()
                .iter()
                .find(|c| c["id"] == id)
                .unwrap()
                .clone()
        };
        assert_eq!(ch("13-33")["composition"], "mixed");
        assert_eq!(ch("10-34")["composition"], "both");
        assert_eq!(
            f["layers"],
            json!({"personality_only": 1, "design_only": 1, "both": 2})
        );
    }

    #[test]
    fn all_sixteen_ownerships_of_one_channel() {
        let own: [&[u8]; 4] = [&[], &[37], &[40], &[37, 40]];
        let want = [
            [None, None, None, Some("dominance")],
            [None, None, Some("electromagnetic"), Some("compromise")],
            [None, Some("electromagnetic"), None, Some("compromise")],
            [
                Some("dominance"),
                Some("compromise"),
                Some("compromise"),
                Some("companionship"),
            ],
        ];
        for (i, a) in own.iter().enumerate() {
            for (j, b) in own.iter().enumerate() {
                let v = overlay_connection(&set(a), &set(b));
                let got = v["channels"]
                    .as_array()
                    .unwrap()
                    .first()
                    .map(|c| c["category"].as_str().unwrap().to_string());
                assert_eq!(got.as_deref(), want[i][j], "a={a:?} b={b:?}");
            }
        }
        let v = overlay_connection(&set(&[37, 40]), &set(&[40]));
        assert_eq!(v["channels"][0]["holder"], "a");
        assert_eq!(v["categories"]["compromise"], 1);
    }

    #[test]
    fn a_connection_can_define_a_centre_neither_person_has() {
        let v = overlay_connection(&set(&[37]), &set(&[40]));
        let by = |id: &str| {
            v["centers"]
                .as_array()
                .unwrap()
                .iter()
                .find(|c| c["id"] == id)
                .unwrap()["defined_by"]
                .clone()
        };
        assert_eq!(by("heart"), "connection");
        assert_eq!(by("solar_plexus"), "connection");
        assert_eq!(by("head"), "none");
        assert_eq!(v["a"]["definition"], "none");
        assert_eq!(v["composite"]["definition"], "single");
    }

    #[test]
    fn a_transit_gate_can_join_two_islands() {
        // Natal: Sacral-Spleen (27-50) and Root-Solar Plexus (30-41), with 60 hanging at the Root.
        let natal = set(&[27, 50, 41, 30, 60]);
        let bodies: BTreeMap<u8, Vec<String>> = [(3u8, vec!["moon".to_string()])].into();
        let v = overlay_transit(&natal, &set(&[3]), &bodies);
        assert_eq!(v["natal"]["definition"], "split");
        assert_eq!(v["composite"]["definition"], "single");
        assert_eq!(v["islands_joined"], true);
        let c = v["channels"]
            .as_array()
            .unwrap()
            .iter()
            .find(|c| c["id"] == "3-60")
            .unwrap();
        assert_eq!(c["category"], "transit_completes");
        assert_eq!(c["transit_bodies"][0]["bodies"], json!(["moon"]));
        // The same sky without the gate changes nothing.
        let v = overlay_transit(&natal, &set(&[1]), &BTreeMap::new());
        assert_eq!(v["islands_joined"], false);
        assert_eq!(v["categories"]["transit_completes"], 0);
    }
}

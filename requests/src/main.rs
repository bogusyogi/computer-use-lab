//! What does the published command code make of natural requests today?   requests LIST OUT
//! chain = its chain grammar with no saved places. saved = the same with eight well-known sites saved beforehand.
use rightkit_voice_commands::{command_recognition::recognize_command, destinations::{plan_chain, Destination, DestinationRegistry}};
use serde_json::json;
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let empty = DestinationRegistry::new();
    let mut saved = DestinationRegistry::new();
    for (n, u) in [("wikipedia", "https://www.wikipedia.org"), ("youtube", "https://www.youtube.com"), ("gmail", "https://mail.google.com"), ("google maps", "https://maps.google.com"), ("github", "https://github.com"), ("bbc", "https://www.bbc.co.uk"), ("ebay", "https://www.ebay.com"), ("amazon", "https://www.amazon.com")] {
        saved.save(n, &[], Destination::Url(u.into())).unwrap();
    }
    let mut rows = vec![];
    for l in std::fs::read_to_string(&a[1]).unwrap().lines().filter(|l| !l.starts_with('#') && !l.is_empty()) {
        let p: Vec<&str> = l.split('|').collect();
        let t = std::time::Instant::now();
        let one = recognize_command(p[1]);
        let (x, y) = (plan_chain(p[1], &empty), plan_chain(p[1], &saved));
        let us = t.elapsed().as_micros() as u64;
        println!("{} | {}\n    wanted {}\n    single {:?}\n    chain  {:?}\n    saved  {:?}", p[0], p[1], p[2], one, x, y);
        rows.push(json!({"id": p[0], "said": p[1], "wanted": p[2], "single": format!("{one:?}"), "chain": format!("{x:?}"), "saved": format!("{y:?}"), "us": us}));
    }
    std::fs::write(&a[2], json!({"os": std::env::consts::OS, "rows": rows}).to_string()).unwrap();
}

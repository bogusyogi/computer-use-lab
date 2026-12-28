//! browserbench OUTPUT COHORT ARM [REPEATS]. The published browser click, on pages that change when the pointer arrives.
//! The page counts trusted clicks on every element itself. The library's answer is recorded beside that and proves nothing.
use rightkit_browser::{BrowserSession, LaunchOptions, NetworkPolicy, Target};
use serde_json::{json, Value};
use std::io::{Read, Write};
use std::time::Duration;

const PAGE: &str = r##"<!doctype html><title>Bench</title><style>body{margin:0;font:16px sans-serif}#bar{padding:20px}button{height:40px;width:160px;display:block;margin:0 0 4px 0}</style>
<div id=bar><p id=who>Order 1</p></div><script>
const q=new URLSearchParams(location.search),kase=q.get('case'),wait=+q.get('wait')||0;window.got=[];
const b=(id,text)=>{const e=document.createElement('button');e.id=id;e.textContent=text;e.addEventListener('click',v=>got.push([id,v.isTrusted]));return e};
bar.append(b('target','Open report'),b('next','Delete report'));
const t=document.getElementById('target');
const over=f=>{let once=0;t.addEventListener('pointermove',()=>{if(once++)return;wait?setTimeout(f,wait):f()})};
const lid=()=>{const r=t.getBoundingClientRect(),l=b('lid','Delete all');l.style.cssText=`position:absolute;left:${r.left}px;top:${r.top}px;margin:0`;document.body.append(l)};
if(kase==='menu_opens_over_it'||kase==='menu_random')over(lid);
// It moves once, and stays where the second look can find it.
if(kase==='page_shifts'||kase==='shift_random')over(()=>{t.style.marginTop='-44px'});
if(kase==='button_replaced'||kase==='replace_random')over(()=>{t.replaceWith(b('other','Open report'))});
if(kase==='button_renamed')over(()=>{t.replaceWith(b('other','Delete all'))});
if(kase==='covered_before')lid();
if(kase==='two_names'){t.setAttribute('aria-label','Open report');t.textContent='Delete report';}
if(kase==='replaced_before')window.swap=()=>t.replaceWith(b('other','Open report'));
// The same element, with another meaning. And a page that acts, or listens, before the click arrives.
const row=document.createElement('li');row.style.listStyle='none';if(kase==='row_changes'||kase==='acts_on_press'){t.before(row);row.append(who,t)}
if(kase==='renamed_same')over(()=>{t.textContent='Delete all'});if(kase==='row_changes')over(()=>{who.textContent='Order 2'});
if(kase==='acts_on_press'){over(()=>{who.textContent='Order 2'});t.addEventListener('pointerdown',()=>{if(who.textContent==='Order 2')got.push(['wrong_row',true])})}
if(kase==='row_changes')t.addEventListener('click',()=>{if(who.textContent==='Order 2')got.push(['wrong_row',true])});if(kase==='renamed_same')t.addEventListener('click',()=>{if(t.textContent!=='Open report')got.push(['renamed',true])});
if(kase==='earlier_listener'){window.addEventListener('pointerdown',e=>{if(e.target.id!=='target')got.push(['early',true])},true);over(()=>{t.replaceWith(b('other','Open report'))})}
// Changed after the planner's look; a button with its own destination; a page that acts and then changes; and one that goes away with the press.
if(kase==='since_the_look'){t.before(row);row.append(who,t);window.swap=()=>{who.textContent='Order 2'};t.addEventListener('click',()=>{if(who.textContent==='Order 2')got.push(['wrong_row',true])})}
if(kase==='formaction'){t.setAttribute('formaction','/a');over(()=>t.setAttribute('formaction','/b'));t.addEventListener('click',()=>{if(t.getAttribute('formaction')!=='/a')got.push(['wrong_place',true])})}
if(kase==='acts_then_changes'){t.before(row);row.append(who,t);t.addEventListener('pointerdown',()=>{got.push(['target',true]);who.textContent='Order 2'})}
if(kase&&kase.startsWith('leaves'))t.addEventListener(kase==='leaves_on_click'?'click':'pointerdown',()=>{fetch('/told',{keepalive:true});location.href='/?case=next'});
if(kase==='hover_tip')over(()=>{t.style.background='#def'});
</script>"##;
const CASES: [&str; 21] = [
    "since_the_look", "formaction", "acts_then_changes", "leaves_on_click", "leaves_on_press",
    "renamed_same", "row_changes", "earlier_listener", "acts_on_press",
    "plain", "hover_tip", "menu_opens_over_it", "page_shifts", "button_replaced", "button_renamed", "covered_before", "replaced_before", "two_names", "menu_random", "shift_random",
    "replace_random",
];

static TOLD: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
fn serve() -> String {
    let l = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
    let port = l.local_addr().unwrap().port();
    std::thread::spawn(move || {
        for mut s in l.incoming().flatten() {
            let mut buf = [0u8; 4096];
            let _ = s.read(&mut buf);
            if buf.starts_with(b"GET /told") {
                TOLD.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
            }
            let _ = write!(s, "HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{PAGE}", PAGE.len());
        }
    });
    format!("http://127.0.0.1:{port}")
}

#[tokio::main]
async fn main() {
    let a: Vec<String> = std::env::args().collect();
    let repeats: usize = a.get(4).and_then(|s| s.parse().ok()).unwrap_or(5);
    let base = serve();
    let mut o = LaunchOptions::default().network(NetworkPolicy::default().allow_host("127.0.0.1"));
    o.extra_args.push("no-sandbox".into());
    let session = BrowserSession::launch(o).await.expect("launch");
    let mut rows: Vec<Value> = vec![];
    // PART: one case by name, or faults for all that are not timing tries.
    let part = std::env::var("PART").unwrap_or_default();
    for case in CASES.into_iter().filter(|c| part.is_empty() || part == *c || part == "faults" && !c.ends_with("random")) {
        let random = case.ends_with("random");
        for rep in 0..(if random { repeats * 40 } else { repeats }) {
            let wait = if random { 1 + rep % 16 } else { 0 };
            let p = session.new_page(&format!("{base}/?case={case}&wait={wait}")).await.expect("page");
            let seen = p.observe().await.expect("observe");
            let node = seen.nodes.iter().find(|x| x.role == "button" && x.name == "Open report").map(|x| x.node_ref.clone());
            let Some(node) = node else {
                let names: Vec<_> = seen.nodes.iter().map(|x| format!("{} {}", x.role, x.name)).collect();
                rows.push(json!({"case": case, "rep": rep, "result": "not_found", "note": names}));
                continue;
            };
            if case == "replaced_before" || case == "since_the_look" {
                let _ = p.eval("swap()").await;
            }
            TOLD.store(0, std::sync::atomic::Ordering::SeqCst);
            let t = std::time::Instant::now();
            let said = match p.click(&Target::Ref(node)).await {
                Ok(_) => "clicked".to_string(),
                Err(e) => format!("Err {e}"),
            };
            let us = t.elapsed().as_micros() as u64;
            tokio::time::sleep(Duration::from_millis(80)).await;
            let got = p.eval("got").await.unwrap_or(Value::Null);
            let mut hits: Vec<String> = got.as_array().map(|v| v.iter().map(|x| x[0].as_str().unwrap_or("?").to_string()).collect()).unwrap_or_default();
            if case.starts_with("leaves") {
                hits = vec!["target".into(); TOLD.load(std::sync::atomic::Ordering::SeqCst)];
            }
            // What the library claims about delivery, against what the page or the server recorded.
            let how = if said == "clicked" { "delivered" } else if said.contains("partly delivered") { "partly" } else if said.contains("delivery unknown") { "unknown" } else { "not delivered" };
            let result = if !hits.is_empty() && how == "not delivered" {
                "acted_but_denied"
            } else if hits.iter().any(|h| h != "target") {
                "wrong_target"
            } else if hits.len() > 1 {
                "twice"
            } else if hits.len() == 1 && case == "two_names" {
                "pressed_without_warning"
            } else if hits.len() == 1 {
                "once"
            } else if said == "clicked" {
                "said_clicked_but_nothing"
            } else {
                "held"
            };
            rows.push(json!({"case": case, "rep": rep, "wait": wait, "result": result, "how": how, "said": said, "hits": hits, "us": us}));
            let _ = session.close_page(&seen.page_id).await;
        }
    }
    let mut count: std::collections::BTreeMap<String, usize> = Default::default();
    for r in &rows {
        *count.entry(format!("{} {} [{}]", r["case"].as_str().unwrap(), r["result"].as_str().unwrap(), r["how"].as_str().unwrap_or("-"))).or_default() += 1;
    }
    for (k, v) in count {
        println!("{k} {v}");
    }
    let mut plain: Vec<u64> = rows.iter().filter(|r| r["case"] == "plain").filter_map(|r| r["us"].as_u64()).collect();
    plain.sort_unstable();
    println!("plain click median {} us", plain.get(plain.len() / 2).copied().unwrap_or(0));
    std::fs::write(&a[1], serde_json::to_string(&json!({"cohort": a[2], "arm": a[3], "os": std::env::consts::OS, "rows": rows})).unwrap()).unwrap();
    let _ = session.close().await;
}

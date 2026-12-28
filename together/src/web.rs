//! The web half of the job: reach a command through a stored route, press it, and read the code it shows.
use rightkit_browser::{BrowserPage, BrowserSession, LaunchOptions, NetworkPolicy, Target};
use std::io::{Read, Write};
use std::time::Duration;

const PAGE: &str = r##"<!doctype html><title>Orders</title><style>body{margin:0;font:16px sans-serif}button{height:36px;width:150px;margin:2px}div{padding:8px}</style>
<div id=bar></div><div id=menu></div><div id=sub></div><p id=code></p><script>
const q=new URLSearchParams(location.search),moved=q.get('moved')==='1',lidded=q.get('lid')==='1';window.got=[];let once=!lidded;
const home=moved?'Tools':'File',M={File:['New','Save'],Edit:['Undo'],Tools:['Count']};M[home].push('Export');
const b=(n,f)=>{const e=document.createElement('button');e.textContent=n;e.onclick=f;return e};
const show=()=>{const e=b('Show code',()=>{got.push('show');code.textContent=q.get('code')});
 e.addEventListener('pointermove',()=>{if(once)return;once=true;const r=e.getBoundingClientRect(),l=b('Delete all',()=>got.push('delete'));l.style.cssText=`position:absolute;margin:0;left:${r.left}px;top:${r.top}px`;document.body.append(l);setTimeout(()=>l.remove(),900)});return e};
for(const k in M)bar.append(b(k,()=>{sub.replaceChildren();menu.replaceChildren(...M[k].map(n=>b(n,()=>{if(n==='Export')sub.replaceChildren(show(),b('Text',()=>got.push('text')));else got.push(n)})))}));
</script>"##;

pub struct Web {
    session: BrowserSession,
    base: String,
    /// The route learned beforehand. It is only ever a hint: each step needs the live name.
    route: Vec<String>,
}
pub struct Seen {
    pub code: Option<String>,
    pub hits: Vec<String>,
    pub said: String,
    pub clicks: usize,
}

fn serve() -> String {
    let l = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
    let port = l.local_addr().unwrap().port();
    std::thread::spawn(move || {
        for mut s in l.incoming().flatten() {
            let mut buf = [0u8; 4096];
            let _ = s.read(&mut buf);
            let _ = write!(s, "HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{PAGE}", PAGE.len());
        }
    });
    format!("http://127.0.0.1:{port}")
}
/// Presses the one live button with this name. None: there is no such button now.
async fn press(p: &BrowserPage, name: &str, clicks: &mut usize) -> Option<Result<(), String>> {
    let seen = p.observe().await.ok()?;
    let mut v = seen.nodes.iter().filter(|n| n.role == "button" && n.name == name);
    let (one, more) = (v.next()?, v.next());
    if more.is_some() {
        return None;
    }
    *clicks += 1;
    Some(p.click(&Target::Ref(one.node_ref.clone())).await.map(|_| ()).map_err(|e| e.to_string()))
}
async fn follow(p: &BrowserPage, route: &[String], clicks: &mut usize) -> bool {
    for s in route {
        if !matches!(press(p, s, clicks).await, Some(Ok(()))) {
            return false;
        }
    }
    p.observe().await.is_ok_and(|s| s.nodes.iter().any(|n| n.name == "Show code"))
}
impl Web {
    pub async fn start() -> Web {
        let mut o = LaunchOptions::default().network(NetworkPolicy::default().allow_host("127.0.0.1"));
        o.extra_args.push("no-sandbox".into());
        Web { session: BrowserSession::launch(o).await.expect("launch"), base: serve(), route: vec!["File".into(), "Export".into()] }
    }
    pub async fn code(&self, code: &str, fault: &str) -> Result<Seen, String> {
        let url = format!("{}/?code={code}&moved={}&lid={}", self.base, u8::from(fault == "menu_moved"), u8::from(fault == "page_changes"));
        let p = self.session.new_page(&url).await.map_err(|e| e.to_string())?;
        let mut out = Seen { code: None, hits: vec![], said: String::new(), clicks: 0 };
        for _ in 0..3 {
            let mut uncertain = false;
            let mut there = follow(&p, &self.route, &mut out.clicks).await;
            for m in ["File", "Edit", "Tools"] {
                if there {
                    break;
                }
                there = follow(&p, &[m.to_string(), "Export".to_string()], &mut out.clicks).await;
            }
            match press(&p, "Show code", &mut out.clicks).await {
                Some(Err(e)) => {
                    out.said += &format!("{e}; ");
                    // It may have acted. The named result below is read once, and the press is not sent again.
                    uncertain = e.contains("partly delivered") || e.contains("delivery unknown");
                }
                None => out.said += "no such button; ",
                Some(Ok(())) => {}
            }
            tokio::time::sleep(Duration::from_millis(100)).await;
            // The proof is the named result, not that the press returned.
            let c = p.eval("code.textContent").await.ok().and_then(|v| v.as_str().map(str::to_string)).unwrap_or_default();
            if !c.is_empty() {
                out.code = Some(c);
                break;
            }
            if uncertain {
                break;
            }
            tokio::time::sleep(Duration::from_millis(1000)).await;
        }
        let got = p.eval("got").await.map_err(|e| e.to_string())?;
        out.hits = got.as_array().map(|v| v.iter().filter_map(|x| x.as_str().map(str::to_string)).collect()).unwrap_or_default();
        if let Ok(s) = p.observe().await {
            let _ = self.session.close_page(&s.page_id).await;
        }
        Ok(out)
    }
}

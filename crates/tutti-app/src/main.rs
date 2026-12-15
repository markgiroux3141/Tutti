//! `tutti-app`: the composer's window (docs/orchestration/COMPOSER_APP.md decision 1, A). A
//! local server holds one session (`tutti-session`); the views are HTML in the browser
//! (`web/`), which talk to the session only through the calls below.
//!
//! ```text
//! tutti-app [SCORE.ly] [--port 8377] [--root REPO] [--web DIR]
//! ```
//!
//! | call | what |
//! |---|---|
//! | `GET /api/state?part=ID` | the view, the take's pieces (which are rendered), the job |
//! | `POST /api/edit {part, op}` | one edit operation (`tutti_session::edit::apply`) |
//! | `POST /api/knobs {..}` | some of the take's knobs |
//! | `POST /api/undo`, `/api/redo`, `/api/save {path?}` | |
//! | `GET /api/scores`, `POST /api/open {path}`, `POST /api/new {..}` | the score files |
//! | `POST /api/render {part, notes: [i, j] or null}` | start a render in the background |
//! | `GET /api/estimate?part=ID&first=I&last=J` | what a render of those notes would compute |
//! | `POST /api/rehearse {part, notes: [i, j] or null}` | rehearse those notes' starts from rest in the background (`tutti_session::rehearse`): the gestures kept are written as one edit, the passage rendered |
//! | `GET /api/rehearse/estimate?part=ID&first=I&last=J` | what a rehearsal of those notes would compute |
//! | `GET /api/job`, `POST /api/cancel` | its progress |
//! | `GET /api/take/ID.wav` | a finished take, 48 kHz at -20 LUFS |
//!
//! The server listens on 127.0.0.1 only and reads and writes score files under the
//! repository's `data/scores/` only.

mod http;

use http::{Request, Response};
use serde_json::{Value, json};
use std::net::TcpListener;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, MutexGuard};
use std::time::Instant;
use tutti_session::render::{self, Progress, Take, TakeCache};
use tutti_session::session::{merge_knobs, new_score};
use tutti_session::{Library, Session, dsp, rehearse};

/// The render or the rehearsal in the background (one at a time).
#[derive(Default)]
struct Job {
    id: u64,
    /// "render" | "rehearse"
    kind: String,
    /// a rehearsal's report (`rehearse::Report`)
    report: Option<Value>,
    /// "idle" | "running" | "done" | "error" | "cancelled"
    state: String,
    progress: Progress,
    started: Option<Instant>,
    piece_started: Option<Instant>,
    error: Option<String>,
    take: Option<Arc<Take>>,
    /// what was rendered: the score's revision, the part, the notes
    revision: u64,
    part: String,
    window: Option<(usize, usize)>,
}

struct App {
    lib: Arc<Library>,
    session: Arc<Mutex<Session>>,
    cache: Arc<TakeCache>,
    job: Arc<Mutex<Job>>,
    cancel: Arc<AtomicBool>,
    /// seconds of computing per second of music, as last measured
    rate: Arc<Mutex<f64>>,
    web: PathBuf,
}

fn lock<T>(m: &Mutex<T>) -> MutexGuard<'_, T> {
    m.lock().unwrap_or_else(|e| e.into_inner())
}

/// A score file's path from the window: under `data/scores/`, a `.ly`, no way out.
fn score_path(root: &Path, rel: &str) -> Result<PathBuf, String> {
    let rel = rel.replace('\\', "/");
    let ok = rel.starts_with("data/scores/")
        && rel.ends_with(".ly")
        && !rel
            .split('/')
            .any(|c| c == ".." || c.is_empty() || c.starts_with('.'))
        && rel
            .chars()
            .all(|c| c.is_ascii_alphanumeric() || "/_-. ".contains(c));
    if !ok {
        return Err(format!(
            "{rel:?}: a score is a .ly under data/scores/ (letters, digits, _ - and spaces)"
        ));
    }
    Ok(root.join(rel))
}

fn scores(dir: &Path, root: &Path, out: &mut Vec<String>) {
    let Ok(rd) = std::fs::read_dir(dir) else {
        return;
    };
    for e in rd.flatten() {
        let p = e.path();
        if p.is_dir() {
            scores(&p, root, out);
        } else if p.extension().is_some_and(|x| x == "ly")
            && !p.to_string_lossy().ends_with(".edits.ly")
            && let Ok(rel) = p.strip_prefix(root)
        {
            out.push(rel.to_string_lossy().replace('\\', "/"));
        }
    }
}

impl App {
    fn job_json(&self) -> Value {
        let j = lock(&self.job);
        let rate = *lock(&self.rate);
        let elapsed = j.started.map_or(0.0, |t| t.elapsed().as_secs_f64());
        let piece = j.piece_started.map_or(0.0, |t| t.elapsed().as_secs_f64());
        let left = (j.progress.music_s - j.progress.done_s) * rate - piece;
        json!({
            "id": j.id,
            "kind": if j.kind.is_empty() { "render" } else { &j.kind },
            "report": j.report,
            "state": if j.state.is_empty() { "idle" } else { &j.state },
            "progress": j.progress,
            "elapsed_s": elapsed,
            "eta_s": if j.state == "running" { left.max(0.0) } else { 0.0 },
            "error": j.error,
            "revision": j.revision,
            "part": j.part,
            "window": j.window,
            "take": j.take.as_ref().map(|t| json!({
                "id": j.id,
                "seconds": t.seconds,
                "origin_s": t.origin_s,
                "notes": t.notes,
                "places": t.places,
                "unheard": t.unheard,
                "skipped": t.skipped,
                "computed": t.computed,
                "pieces": t.pieces.len(),
                "cost_s": t.cost_s,
                "gain": t.gain,
            })),
        })
    }

    /// Another score is in the session: the last take is not its (revisions start again).
    fn forget_take(&self) {
        self.cancel.store(true, Ordering::Relaxed);
        let mut j = lock(&self.job);
        j.take = None;
        if j.state != "running" {
            j.state = "idle".into();
        }
        j.revision = 0;
    }

    /// What the window draws: the view, the pieces a render would compute, the job.
    fn state(&self, part: Option<&str>) -> Result<Value, String> {
        let s = lock(&self.session);
        let view = s.view(part)?;
        let rate = *lock(&self.rate);
        let pieces = s
            .plan(&view.part.part)
            .and_then(|p| render::pieces(&p.planned, &p.instrument, None, &p.opts, &self.cache))
            .unwrap_or_default();
        drop(s);
        Ok(json!({
            "view": view,
            "pieces": pieces,
            "cost_per_s": rate,
            "cut_rest_s": render::CUT_REST_S,
            "ring_db": render::RING_DB,
            "instruments": self.lib.instruments(),
            "job": self.job_json(),
        }))
    }

    /// What a render of the notes `window` would compute: its pieces, and which are rendered.
    fn estimate(&self, part: &str, window: Option<(usize, usize)>) -> Result<Value, String> {
        let s = lock(&self.session);
        let p = s.plan(part)?;
        let pieces = render::pieces(&p.planned, &p.instrument, window, &p.opts, &self.cache)?;
        let music_s: f64 = pieces.iter().filter(|p| !p.cached).map(|p| p.take_s).sum();
        Ok(json!({
            "revision": s.revision(),
            "pieces": pieces,
            "music_s": music_s,
            "cost_per_s": *lock(&self.rate),
        }))
    }

    fn render(&self, part: &str, window: Option<(usize, usize)>) -> Result<Value, String> {
        let mut j = lock(&self.job);
        if j.state == "running" {
            return Err("a render is running: wait for it or cancel it".into());
        }
        let (planned, revision) = {
            let s = lock(&self.session);
            (s.plan(part)?, s.revision())
        };
        // what it will cost, before anything is computed
        let todo = render::pieces(
            &planned.planned,
            &planned.instrument,
            window,
            &planned.opts,
            &self.cache,
        )?;
        let music_s: f64 = todo.iter().filter(|p| !p.cached).map(|p| p.take_s).sum();
        j.id += 1;
        j.kind = "render".into();
        j.report = None;
        j.state = "running".into();
        j.progress = Progress {
            pieces: todo.iter().filter(|p| !p.cached).count(),
            music_s,
            ..Progress::default()
        };
        j.started = Some(Instant::now());
        j.piece_started = None;
        j.error = None;
        j.revision = revision;
        j.part = part.to_string();
        j.window = window;
        let id = j.id;
        drop(j);
        self.cancel.store(false, Ordering::Relaxed);
        let (job, cancel, cache, rate) = (
            self.job.clone(),
            self.cancel.clone(),
            self.cache.clone(),
            self.rate.clone(),
        );
        std::thread::spawn(move || {
            let progress = |p: &Progress| {
                let mut j = lock(&job);
                j.progress = p.clone();
                j.piece_started = (p.current_s > 0.0).then(Instant::now);
            };
            let out = render::render(
                &planned.planned,
                &planned.instrument,
                window,
                &planned.opts,
                &cache,
                &progress,
                &cancel,
                // composing: the sound toward the top alone (the channels are a room render's)
                false,
            );
            let mut j = lock(&job);
            j.piece_started = None;
            match out {
                Ok(t) => {
                    if t.computed_music_s > 1.0 {
                        *lock(&rate) = t.cost_s / t.computed_music_s;
                    }
                    j.take = Some(Arc::new(t));
                    j.state = "done".into();
                }
                Err(e) if e == "cancelled" => j.state = "cancelled".into(),
                Err(e) => {
                    j.error = Some(e);
                    j.state = "error".into();
                }
            }
        });
        Ok(json!({ "id": id, "music_s": music_s }))
    }

    /// What a rehearsal of the notes `window` would compute at most.
    fn rehearse_estimate(
        &self,
        part: &str,
        window: Option<(usize, usize)>,
    ) -> Result<Value, String> {
        let s = lock(&self.session);
        let p = s.plan(part)?;
        let set = self.lib.rehearsal(&p.instrument.family)?;
        let (pieces, takes, music_s) = rehearse::estimate(
            &p.planned,
            &p.instrument,
            &set,
            window,
            &p.opts,
            &self.cache,
        )?;
        Ok(json!({
            "pieces": pieces,
            "takes": takes,
            "music_s": music_s,
            "gestures": set.gestures(&p.instrument.name)?.len(),
            "jobs": render::jobs(),
            "cost_per_s": *lock(&self.rate),
        }))
    }

    /// Rehearse the notes `window` (None: the part) in the background: the tries, the
    /// gestures kept written into the score as one edit (unless it changed meanwhile), the
    /// passage played as chosen and rendered for the ear.
    fn rehearse(&self, part: &str, window: Option<(usize, usize)>) -> Result<Value, String> {
        let mut j = lock(&self.job);
        if j.state == "running" {
            return Err("a render is running: wait for it or cancel it".into());
        }
        let (planned, revision) = {
            let s = lock(&self.session);
            (s.plan(part)?, s.revision())
        };
        let set = self.lib.rehearsal(&planned.instrument.family)?;
        let (_, takes, music_s) = rehearse::estimate(
            &planned.planned,
            &planned.instrument,
            &set,
            window,
            &planned.opts,
            &self.cache,
        )?;
        j.id += 1;
        j.kind = "rehearse".into();
        j.report = None;
        j.state = "running".into();
        j.progress = Progress {
            pieces: takes,
            music_s,
            ..Progress::default()
        };
        j.started = Some(Instant::now());
        j.piece_started = None;
        j.error = None;
        j.revision = revision;
        j.part = part.to_string();
        j.window = window;
        let id = j.id;
        drop(j);
        self.cancel.store(false, Ordering::Relaxed);
        let (job, cancel, cache, session) = (
            self.job.clone(),
            self.cancel.clone(),
            self.cache.clone(),
            self.session.clone(),
        );
        let part = part.to_string();
        std::thread::spawn(move || {
            let progress = |p: &Progress| {
                let mut j = lock(&job);
                j.progress = p.clone();
                j.piece_started = (p.current_s > 0.0).then(Instant::now);
            };
            let jobs = render::jobs();
            let run = || -> Result<(rehearse::Report, Take, u64, (usize, usize)), String> {
                let (mut report, pins) = rehearse::rehearse(
                    &planned.planned,
                    &planned.instrument,
                    &set,
                    window,
                    &planned.opts,
                    &cache,
                    &progress,
                    &cancel,
                    jobs,
                )?;
                if report.notes.is_empty() {
                    return Err(format!(
                        "nothing to rehearse there: no note starts from rest with a start \
                         of its own to weigh{}",
                        match report.pinned {
                            0 => String::new(),
                            k => format!(" ({k} left alone: attack_x or start_x pinned)"),
                        }
                    ));
                }
                let (now, revision) = {
                    let mut s = lock(&session);
                    if s.revision() != revision {
                        return Err(
                            "the score changed while the passage was rehearsed: nothing \
                             was written"
                                .into(),
                        );
                    }
                    if !pins.is_empty() {
                        s.pin(&part, &pins)?;
                    }
                    (s.plan(&part)?, s.revision())
                };
                let passage = rehearse::verify(
                    &mut report,
                    &now.planned,
                    &now.instrument,
                    &set,
                    &now.opts,
                    &cache,
                    &progress,
                    &cancel,
                    jobs,
                )?
                .ok_or("the rehearsed notes are in no piece")?;
                // the passage as its pieces were rehearsed (a range cut inside a piece is
                // another performance)
                let t = render::render(
                    &now.planned,
                    &now.instrument,
                    Some(passage),
                    &now.opts,
                    &cache,
                    &progress,
                    &cancel,
                    false,
                )?;
                Ok((report, t, revision, passage))
            };
            let out = run();
            let mut j = lock(&job);
            j.piece_started = None;
            match out {
                Ok((report, t, revision, passage)) => {
                    j.report = serde_json::to_value(&report).ok();
                    j.take = Some(Arc::new(t));
                    j.revision = revision;
                    j.window = Some(passage);
                    j.state = "done".into();
                }
                Err(e) if e == "cancelled" => j.state = "cancelled".into(),
                Err(e) => {
                    j.error = Some(e);
                    j.state = "error".into();
                }
            }
        });
        Ok(json!({ "id": id, "music_s": music_s, "takes": takes }))
    }

    fn handle(&self, r: &Request) -> Result<Response, String> {
        let body = || -> Result<Value, String> {
            if r.body.is_empty() {
                return Ok(json!({}));
            }
            serde_json::from_slice(&r.body).map_err(|e| format!("the request's JSON: {e}"))
        };
        let part = |v: &Value| v["part"].as_str().map(str::to_string);
        match (r.method.as_str(), r.path.as_str()) {
            ("GET", "/api/state") => Ok(Response::json(
                &self.state(r.query.get("part").map(String::as_str))?,
            )),
            ("GET", "/api/job") => Ok(Response::json(&self.job_json())),
            ("GET", "/api/estimate") => {
                let part = r.query.get("part").ok_or("an estimate names its part")?;
                let n = |k: &str| r.query.get(k).and_then(|v| v.parse::<usize>().ok());
                let window = n("first").zip(n("last"));
                Ok(Response::json(&self.estimate(part, window)?))
            }
            ("GET", "/api/scores") => {
                let mut out = vec![];
                scores(
                    &self.lib.root.join("data").join("scores"),
                    &self.lib.root,
                    &mut out,
                );
                out.sort();
                Ok(Response::json(&json!(out)))
            }
            ("POST", "/api/edit") => {
                let v = body()?;
                let p = part(&v).ok_or("an edit names its part")?;
                lock(&self.session).edit(&p, &v["op"])?;
                Ok(Response::json(&self.state(Some(&p))?))
            }
            ("POST", "/api/knobs") => {
                let v = body()?;
                let mut s = lock(&self.session);
                let k = merge_knobs(&s.knobs, &v["knobs"])?;
                // refuse knobs the planners can't read, before they are kept
                let old = std::mem::replace(&mut s.knobs, k.clone());
                let first = s.parts().first().map(|p| p.id.clone());
                let ok = match part(&v).or(first) {
                    Some(p) => s.plan(&p).map(|_| ()),
                    None => Ok(()),
                };
                s.knobs = old;
                ok?;
                s.set_knobs(k);
                drop(s);
                Ok(Response::json(&self.state(part(&v).as_deref())?))
            }
            ("POST", "/api/undo") | ("POST", "/api/redo") => {
                let v = body()?;
                let mut s = lock(&self.session);
                if r.path.ends_with("undo") {
                    s.undo();
                } else {
                    s.redo();
                }
                drop(s);
                let p = part(&v);
                Ok(Response::json(
                    &self.state(p.as_deref()).or_else(|_| self.state(None))?,
                ))
            }
            ("POST", "/api/save") => {
                let v = body()?;
                let path = match v["path"].as_str() {
                    Some(p) => Some(score_path(&self.lib.root, p)?),
                    None => None,
                };
                lock(&self.session).save(path)?;
                Ok(Response::json(&self.state(part(&v).as_deref())?))
            }
            ("POST", "/api/open") => {
                let v = body()?;
                let rel = v["path"].as_str().ok_or("open needs a path")?;
                let s = Session::open(self.lib.clone(), score_path(&self.lib.root, rel)?)?;
                s.view(None)?;
                *lock(&self.session) = s;
                self.forget_take();
                Ok(Response::json(&self.state(None)?))
            }
            ("POST", "/api/new") => {
                let v = body()?;
                let instrument = v["instrument"].as_str().unwrap_or("violin");
                self.lib.instrument(instrument)?;
                let text = new_score(
                    v["title"].as_str().unwrap_or("Untitled"),
                    v["part"].as_str().unwrap_or("p"),
                    instrument,
                    (
                        v["num"].as_u64().unwrap_or(4) as u32,
                        v["den"].as_u64().unwrap_or(4) as u32,
                    ),
                    v["bpm"].as_u64().unwrap_or(80) as u32,
                    v["bars"].as_u64().unwrap_or(8) as u32,
                );
                let mut s = Session::from_text(self.lib.clone(), &text)?;
                s.view(None)?;
                if let Some(p) = v["path"].as_str() {
                    let path = score_path(&self.lib.root, p)?;
                    if path.exists() {
                        return Err(format!("{p} exists already"));
                    }
                    s.save(Some(path))?;
                }
                *lock(&self.session) = s;
                self.forget_take();
                Ok(Response::json(&self.state(None)?))
            }
            ("POST", "/api/render") => {
                let v = body()?;
                let p = part(&v).ok_or("a render names its part")?;
                let window = match &v["notes"] {
                    Value::Array(a) if a.len() == 2 => Some((
                        a[0].as_u64().ok_or("notes: [first, last]")? as usize,
                        a[1].as_u64().ok_or("notes: [first, last]")? as usize,
                    )),
                    _ => None,
                };
                Ok(Response::json(&self.render(&p, window)?))
            }
            ("GET", "/api/rehearse/estimate") => {
                let part = r.query.get("part").ok_or("an estimate names its part")?;
                let n = |k: &str| r.query.get(k).and_then(|v| v.parse::<usize>().ok());
                let window = n("first").zip(n("last"));
                Ok(Response::json(&self.rehearse_estimate(part, window)?))
            }
            ("POST", "/api/rehearse") => {
                let v = body()?;
                let p = part(&v).ok_or("a rehearsal names its part")?;
                let window = match &v["notes"] {
                    Value::Array(a) if a.len() == 2 => Some((
                        a[0].as_u64().ok_or("notes: [first, last]")? as usize,
                        a[1].as_u64().ok_or("notes: [first, last]")? as usize,
                    )),
                    _ => None,
                };
                Ok(Response::json(&self.rehearse(&p, window)?))
            }
            ("POST", "/api/cancel") => {
                self.cancel.store(true, Ordering::Relaxed);
                Ok(Response::json(&self.job_json()))
            }
            ("GET", p) if p.starts_with("/api/take/") => {
                let j = lock(&self.job);
                let want = p
                    .trim_start_matches("/api/take/")
                    .trim_end_matches(".wav")
                    .parse::<u64>()
                    .ok();
                match (&j.take, want) {
                    (Some(t), Some(id)) if id == j.id || j.state == "running" => Ok(Response {
                        status: 200,
                        content_type: "audio/wav",
                        body: dsp::wav_f32(&t.samples, t.fs),
                    }),
                    _ => Ok(Response::error(404, "that take is gone: render again")),
                }
            }
            ("GET", p) => Ok(self.file(p)),
            _ => Ok(Response::error(404, "no such call")),
        }
    }

    /// A file of the window (`web/`).
    fn file(&self, path: &str) -> Response {
        let rel = if path == "/" {
            "index.html"
        } else {
            &path[1..]
        };
        let plain = rel
            .chars()
            .all(|c| c.is_ascii_alphanumeric() || "._-/".contains(c))
            && !rel.contains("..")
            && !rel.starts_with('/');
        let content_type = match rel.rsplit('.').next() {
            Some("html") => "text/html; charset=utf-8",
            Some("js") => "text/javascript; charset=utf-8",
            Some("css") => "text/css; charset=utf-8",
            Some("svg") => "image/svg+xml",
            Some("png") => "image/png",
            _ => "",
        };
        if !plain || content_type.is_empty() {
            return Response::error(404, "no such file");
        }
        match std::fs::read(self.web.join(rel)) {
            Ok(body) => Response {
                status: 200,
                content_type,
                body,
            },
            Err(_) => Response::error(404, "no such file"),
        }
    }
}

fn flag(args: &[String], name: &str) -> Option<String> {
    args.iter()
        .position(|a| a == name)
        .and_then(|i| args.get(i + 1).cloned())
}

fn main() -> Result<(), String> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let root = flag(&args, "--root")
        .map(PathBuf::from)
        .unwrap_or_else(Library::default_root);
    let port: u16 = flag(&args, "--port")
        .map(|p| p.parse().map_err(|_| "--port: a number".to_string()))
        .transpose()?
        .unwrap_or(8377);
    let web = flag(&args, "--web")
        .map(PathBuf::from)
        .unwrap_or_else(|| Path::new(env!("CARGO_MANIFEST_DIR")).join("web"));
    let lib = Arc::new(Library::new(&root)?);
    let flags_with_value = ["--root", "--port", "--web"];
    let score = args
        .iter()
        .enumerate()
        .find(|(i, a)| {
            !a.starts_with("--") && (*i == 0 || !flags_with_value.contains(&args[i - 1].as_str()))
        })
        .map(|(_, a)| PathBuf::from(a));
    let session = match score {
        Some(p) => Session::open(lib.clone(), p)?,
        None => {
            let first = root
                .join("data")
                .join("scores")
                .join("sketches")
                .join("violin_phrase.ly");
            if first.is_file() {
                Session::open(lib.clone(), first)?
            } else {
                Session::from_text(
                    lib.clone(),
                    &new_score("Untitled", "vn", "violin", (4, 4), 80, 8),
                )?
            }
        }
    };
    let app = Arc::new(App {
        cache: Arc::new(TakeCache::new(Some(
            root.join("cache").join("composer").join("takes"),
        ))),
        lib,
        session: Arc::new(Mutex::new(session)),
        job: Arc::default(),
        cancel: Arc::default(),
        rate: Arc::new(Mutex::new(render::COST_PER_S)),
        web,
    });
    let listener = TcpListener::bind(("127.0.0.1", port))
        .map_err(|e| format!("port {port}: {e} (another tutti-app? try --port)"))?;
    println!("tutti composer: http://127.0.0.1:{port}/");
    for stream in listener.incoming().flatten() {
        let app = app.clone();
        std::thread::spawn(move || {
            let resp = match http::read(&stream) {
                Ok(req) => app
                    .handle(&req)
                    .unwrap_or_else(|e| Response::error(400, &e)),
                Err(e) => Response::error(400, &e),
            };
            http::write(&stream, &resp);
        });
    }
    Ok(())
}

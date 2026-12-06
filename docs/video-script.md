# PROJECT SENTINEL — Demo Video Script

**Team Spartans · TRIV224**
**TRIVORA 2026 · Generative AI × Cloud**

Target length **3:40** (hard cap 4:00) · 1920×1080 · 30 or 60 fps · 16:9
Live: <https://project-sentinel-lia3.onrender.com> · Repo: <https://github.com/livingparadox006/project-sentinel>

---

## 1. The story in one line

> An alert is not an answer. Sentinel turns it into a decision, a safe repair, and proof it worked.

Arc: **Hook → problem → live repair → safety → depth → proof → invitation.**

Tone: calm, factual, confident. No hype adjectives. Let the screen prove the claims.

---

## 2. Shot-by-shot script

### Scene 1 — Cold open · 0:00–0:14

| | |
|---|---|
| **Picture** | Live dashboard, Overview tab. Cursor still. One beat of silence before the voice. |
| **On screen** | Lower third: `PROJECT SENTINEL · Team Spartans · TRIV224` |
| **Voiceover** | "At 2 a.m., an alert is not an answer. Someone still has to work out what broke, what to do about it — and whether the fix actually worked." |

### Scene 2 — Title · 0:14–0:24

| | |
|---|---|
| **Picture** | Slide 1 cover. Slow push-in 2%. |
| **On screen** | `PROJECT SENTINEL` · `SPARTANS · TRIV224` |
| **Voiceover** | "This is Project Sentinel: autonomous operations that detect, explain, repair — and prove it. Team Spartans, TRIV224." |

### Scene 3 — The gap · 0:24–0:44

| | |
|---|---|
| **Picture** | Slide 2. Highlight each of the three cards in turn (subtle zoom or callout). |
| **On screen** | `Detection is solved. Operation is not.` |
| **Voiceover** | "Monitoring tools watch. People operate. Alerts pile up, recovery is manual, and one config line can take production down. The gap is not detection — it is everything after the alert." |

### Scene 4 — The loop · 0:44–1:02

| | |
|---|---|
| **Picture** | Slide 3. Animate a left-to-right wipe across the five chevrons as each is named. |
| **On screen** | `DETECT · DIAGNOSE · DECIDE · ACT · VERIFY` |
| **Voiceover** | "Sentinel closes that loop in five stages: detect, diagnose, decide, act, verify. The AI explains. The system decides. And no fix is trusted until it has been measured." |

### Scene 5 — Demo intro · 1:02–1:10

| | |
|---|---|
| **Picture** | Slide 4 for two seconds, then cut to the dashboard at 110% zoom. |
| **On screen** | `ACT 1 — CPU runaway` |
| **Voiceover** | "Two real failures, repaired live. First: a CPU runaway." |

### Scene 6 — CPU fault, Tiger approval, verified recovery · 1:10–1:48

**Click path**

1. Overview → **Inject CPU loop**.
2. Let the monitor tick (5 s). Speed up the wait 2–3× in the edit if needed.
3. Open the incident card: evidence `E1…E6`, diagnosis citing `E1`, proposed `restart_service`, risk **Tiger**.
4. Click **Approve** → approver name `Subash` → confirm.
5. Hold on the verification panel: before/after metrics, incident status **recovered**.

| | |
|---|---|
| **Picture** | Screen recording. Cursor highlight on. Zoom into the risk badge and the evidence refs. |
| **On screen** | `evidence-cited RCA` → `Tiger: one click + rollback` → `verified recovered` |
| **Voiceover** | "One click injects a real fault — a busy thread pins the CPU. Sentinel detects sustained load with thresholds and a z-score, builds an evidence pack, and diagnoses the loop. The proposed restart is a Tiger action: one click, rollback ready. After approval it executes, re-measures, and marks the incident recovered." |

### Scene 7 — Change Guard · 1:48–2:16

**Click path**

1. **Change Guard** tab.
2. Paste `{"workers": 0}` → **Check change**.
3. Hold on the **Demon / RISKY** verdict and the predicted impact.
4. Click **Apply anyway to demo app**.
5. Service breaks → incident appears → approve the revert → **recovered**.

| | |
|---|---|
| **Picture** | Screen recording. Pause 1.5 s on the Demon verdict so viewers can read it. |
| **On screen** | `Pre-change guard: block it before it ships` |
| **Voiceover** | "Second: a bad config change. Before it ships, Change Guard predicts the blast radius and flags it at Demon level. We apply it anyway — the service breaks. Sentinel detects the outage, proposes a revert, and recovers it." |

### Scene 8 — God-level lockdown · 2:16–2:36

**Click path**

1. Overview → **🌌 Simulate God threat**.
2. Hold on the lockdown banner and the blocked action.
3. Unlock with code `SENTINEL-2026` and approver name.
4. Hold on the restored state.

| | |
|---|---|
| **Picture** | Screen recording. Red accent; slow 10% push on the banner. |
| **On screen** | `GOD = containment, never destruction` |
| **Voiceover** | "For anything that could destroy data, Sentinel refuses. A God-level action triggers lockdown: quarantine, traffic cut, data preserved. Only a human with the unlock code can release it. Containment — never destruction." |

### Scene 9 — Beast risk model · 2:36–2:52

| | |
|---|---|
| **Picture** | Slide 5. Sweep across Wolf → God as each is named. |
| **On screen** | `The AI can only raise risk` |
| **Voiceover** | "Every action sits on a five-level beast scale. The AI can only raise the level, never lower it. So prompt injection can buy an attacker more approvals — never fewer." |

### Scene 10 — Knowledge base + operator inbox · 2:52–3:14

| | |
|---|---|
| **Picture** | Slide 8 (quick pan across the chart), then slide 9. |
| **On screen** | `200 playbooks · 39 domains · ranked by danger` |
| **Voiceover** | "Under the hood: two hundred playbooks across thirty-nine domains. When nothing matches exactly, fuzzy matching composes the nearest fix — and the uncertainty raises risk. Every incident arrives as a decision: what happened, how to solve it, how it was solved, and what is still pending — ranked by danger, not by clock." |

### Scene 11 — AI guardrails + cloud · 3:14–3:32

| | |
|---|---|
| **Picture** | Slide 10, then slide 12. |
| **On screen** | `evidence-only · allowlisted · hash-chained` |
| **Voiceover** | "The model must cite real evidence. Actions are allowlisted. A SHA-256 hash chain exposes any edited history. And the whole system runs as one service on Render's free tier — dashboard, demo lab, and monitor in one process." |

### Scene 12 — Proof and close · 3:32–3:50

**Click path (optional insert)**: Eval tab → **Run evaluation** → cut to the finished **7/7 × 5** card.

| | |
|---|---|
| **Picture** | Slide 16, with the eval card sliding in for 2 s. End on the QR code and links. |
| **On screen** | `7/7 detected · RCA · evidence · action · recovered` · `TRIV224` · `subashchanderboss555@gmail.com` |
| **Voiceover** | "Seven scenarios, five dimensions, seven out of seven — detected, diagnosed, evidenced, actioned, recovered. Project Sentinel is live right now at project-sentinel-lia3.onrender.com. Team Spartans, TRIV224. Scan the code and break it yourself." |

---

## 3. Clean narration track (for recording the voice)

Read at ~145–155 words per minute. Pause where marked `//`.

> At 2 a.m., an alert is not an answer. Someone still has to work out what broke, what to do about it — and whether the fix actually worked. //
>
> This is Project Sentinel: autonomous operations that detect, explain, repair — and prove it. Team Spartans, TRIV224. //
>
> Monitoring tools watch. People operate. Alerts pile up, recovery is manual, and one config line can take production down. The gap is not detection — it is everything after the alert. //
>
> Sentinel closes that loop in five stages: detect, diagnose, decide, act, verify. The AI explains. The system decides. And no fix is trusted until it has been measured. //
>
> Two real failures, repaired live. First: a CPU runaway. //
>
> One click injects a real fault — a busy thread pins the CPU. Sentinel detects sustained load with thresholds and a z-score, builds an evidence pack, and diagnoses the loop. The proposed restart is a Tiger action: one click, rollback ready. After approval it executes, re-measures, and marks the incident recovered. //
>
> Second: a bad config change. Before it ships, Change Guard predicts the blast radius and flags it at Demon level. We apply it anyway — the service breaks. Sentinel detects the outage, proposes a revert, and recovers it. //
>
> For anything that could destroy data, Sentinel refuses. A God-level action triggers lockdown: quarantine, traffic cut, data preserved. Only a human with the unlock code can release it. Containment — never destruction. //
>
> Every action sits on a five-level beast scale. The AI can only raise the level, never lower it. So prompt injection can buy an attacker more approvals — never fewer. //
>
> Under the hood: two hundred playbooks across thirty-nine domains. When nothing matches exactly, fuzzy matching composes the nearest fix — and the uncertainty raises risk. Every incident arrives as a decision: what happened, how to solve it, how it was solved, and what is still pending — ranked by danger, not by clock. //
>
> The model must cite real evidence. Actions are allowlisted. A SHA-256 hash chain exposes any edited history. And the whole system runs as one service on Render's free tier — dashboard, demo lab, and monitor in one process. //
>
> Seven scenarios, five dimensions, seven out of seven — detected, diagnosed, evidenced, actioned, recovered. Project Sentinel is live right now at project-sentinel-lia3.onrender.com. Team Spartans, TRIV224. Scan the code and break it yourself.

---

## 4. 60-second cut (submission portals)

| Time | Picture | Voiceover |
|---|---|---|
| 0:00–0:06 | Dashboard alert arrives | "An alert is not an answer." |
| 0:06–0:14 | Slide 1 | "Project Sentinel — detect, explain, repair, prove. Team Spartans, TRIV224." |
| 0:14–0:24 | Slide 3 | "One loop: detect, diagnose, decide, act, verify. The AI explains; the system decides." |
| 0:24–0:38 | CPU demo → approver → recovered | "A real CPU fault, a Tiger-level restart, and a verified recovery." |
| 0:38–0:48 | Change Guard → Demon | "A bad config is caught before it ships — then recovered when it breaks anyway." |
| 0:48–0:54 | God lockdown | "God-level threats are contained, never executed." |
| 0:54–1:00 | Slide 16 + 7/7 card | "200 playbooks, 7 out of 7 on the eval. Live now. Scan and break it." |

---

## 5. Text overlays / lower thirds

- 0:00 `PROJECT SENTINEL · Team Spartans · TRIV224`
- 0:24 `Detection is solved. Operation is not.`
- 0:44 `DETECT → DIAGNOSE → DECIDE → ACT → VERIFY`
- 1:10 `ACT 1 · CPU runaway`
- 1:34 `Tiger · one click + rollback`
- 1:48 `ACT 2 · Bad config change`
- 1:56 `Demon · blocked before it ships`
- 2:16 `GOD · containment, never destruction`
- 2:36 `The AI can only raise risk`
- 2:52 `200 playbooks · 39 domains`
- 3:14 `Evidence-only · allowlisted · hash-chained`
- 3:32 `7/7 × 5 dimensions`

Keep overlays in the lower-left, 8% margin, 32 px, semibold, white on a 60% navy scrim. Never cover the evidence refs or the risk badge.

---

## 6. Recording checklist

**Before recording**

1. Open the live URL **5 minutes early** so the free instance is awake. Confirm `/api/overview` returns 200.
2. Browser: 1920×1080, zoom 110%, bookmarks bar hidden, one tab only, cursor highlight on.
3. **Reset demo app** so the dashboard starts clean. Do not run the full eval before the demo.
4. Close Slack/email/notifications. No API keys or `.env` on screen.
5. Test mic for 10 s; record a clap or marker for sync.

**During recording**

- Move the cursor deliberately; pause 1 s before each click.
- Hold 1.5–2 s on: the risk badge, the evidence refs, the verification panel, the lockdown banner.
- If detection takes longer than 20 s, keep rolling and speed up that segment 2–3× in the edit.
- Read one sentence per breath; re-take a line rather than the whole scene.

**Edit**

- Cut all dead time. Target 3:40, never exceed 4:00.
- Music bed at −26 dB under the voice; duck to −30 dB during the demo.
- Loudness −14 LUFS, true peak −1 dB.
- Burn in captions; verify the email and URLs are readable at 1080p.
- Final frame: hold the QR code for 4 s.

**Fallback**

- If Render cold-starts or the eval is slow, record the same flow locally at `127.0.0.1:8000`
  and keep the live URL in the final shot. Say "the same build is deployed on Render" — do not
  imply the local recording is the cloud instance.
- If a fault does not fire, **Reset demo app** and re-inject; cut the retry.
- Keep a pre-recorded 7/7 eval card as an insert if the live eval exceeds 60 s.

---

## 7. Assets

- Deck: [`PROJECT SENTINEL - Pitch Deck.pptx`](../PROJECT%20SENTINEL%20-%20Pitch%20Deck.pptx)
- Slides as stills: export slide 1, 2, 3, 4, 5, 8, 9, 10, 12, 16 at 1920×1080 for overlays.
- QR: points to the live dashboard.
- Contact: `subashchanderboss555@gmail.com` · Team ID `TRIV224`.

---

## 8. Final cut as recorded (1:58)

The submitted video is a **1:58 animated walkthrough** of the deck (1280×720, 30 fps, H.264 + AAC mono). Narration was generated with a neural male voice and **timed to the actual scene cuts**, not dropped in at 0:00.

Files:

- `PROJECT SENTINEL - Demo Final.mp4` — primary (en-US-AndrewNeural)
- `PROJECT SENTINEL - Demo Final (Brian alt).mp4` — alternate voice (en-US-BrianNeural)
- `docs/demo-subtitles.srt` — the 12 burned-in cues, for re-use or re-upload
- Watch page: <https://livingparadox006.github.io/project-sentinel/>

### Scene map and narration

| In | Scene | Voiceover |
|---|---|---|
| 0:00 | Live dashboard | At two a.m., an alert is not an answer. Someone still has to find out what broke. |
| 0:08 | Title card | Team Spartans presents Project Sentinel. |
| 0:12 | Detection is solved. Operation is not. | Monitoring tools watch. People operate. Alerts pile up, recovery is manual, and one config line can take production down. |
| 0:22 | Five-stage loop | Five stages: detect, diagnose, decide, act, verify. The AI explains; the system decides. |
| 0:31 | Two real failures / ACT 1 | Two real failures, repaired live. First: CPU runaway. |
| 0:36 | CPU fault → Tiger approval → recovered | One click injects a real fault — a busy thread pins the CPU. Sentinel detects sustained load, explains the loop, and proposes a restart at Tiger level. Approve once. It executes, re-measures, and proves recovery. |
| 0:52 | Change Guard → Demon → apply → recovery | Second: a bad config change. Change Guard predicts the blast radius and flags it Demon before it ships. We apply it anyway. The service breaks — Sentinel reverts it, and proves recovery. |
| 1:08 | God lockdown → unlock | Anything that could destroy data is refused. God level means containment, never destruction. The code is accepted and the lock is released. |
| 1:18 | Beast scale (Wolf → God) | Every action sits on a beast scale, from Wolf to God. The AI can only raise risk, never lower it. |
| 1:28 | 200 playbooks · 39 domains | Two hundred playbooks, thirty-nine domains. |
| 1:32 | Incident inbox | Every incident arrives as a decision: what happened, how to fix it, what is pending. |
| 1:38 | Evidence-only → allowlisted → hash-chained | The model cites evidence; actions are allowlisted. |
| 1:42 | One service, one process | One service, one process, on Render. |
| 1:46 | 7/7 × 5 | Seven scenarios, five dimensions — seven out of seven, every time. |
| 1:52 | QR + live URL + team | Project Sentinel is live right now. Scan the code, and break it yourself. |

### Subtitles

The original recording had step captions that changed every 1–2 seconds — over 370 words per
minute in the demo section, which no natural voice can read. So the captions were replaced
during the two demo acts (0:35–1:18):

- The old caption band is softened with a box blur.
- New subtitles transcribe the narration **word for word**, timed from the TTS sentence
  boundaries, so voice and text always agree.
- Slide sections keep their own large typography; no duplicate subtitles are drawn over them.

### Audio spec

- −16 LUFS integrated, −1.7 dB true peak, no clipping.
- Mono 44.1 kHz AAC at 192 kbps (source voice is mono, so stereo buys nothing).
- Video re-encoded at CRF 19 so the subtitle band can be composited; source is 720p30.

### To rebuild

The build script lives at `/tmp/sentinel_vo/build_subs.py` (session-local). It uses
`edge-tts` (sentence boundaries for cue timing), `numpy` for sample-accurate placement,
and `imageio-ffmpeg` for the blur, subtitle burn-in and mux. Install with:

```bash
pip install edge-tts imageio-ffmpeg numpy
python build_subs.py
```

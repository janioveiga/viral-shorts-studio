---
name: stage-08-qa-gates
description: Stage 8 of Viral Shorts Studio. Executes Gate 3 forensic audio/motion telemetry, 4-frame transition seam strips, automated Gemini Decision-2 scoring, and cold-context video-qa-reviewer visual sign-off.
---

# Stage 08 — Forensic Gate 3 QA & Sign-Off

Never deliver a video before Gate 3 passes cleanly.

1. **Run forensic audio/motion telemetry + sheet extraction:**
   ```bash
   python scripts/audit_motion.py work/<slug>/out_master.mp4 -o work/<slug>/audit --grid-frames 16
   ```
   Verify `audit_motion.json`:
   - Integrated loudness `-14 ± 1.5 LUFS`, true peak `<= -1.0 dBTP`, zero dead-air `> 1.2s`.
   - `max_static_hold_s <= 4.5s` (no slideshow stall).
2. **Run Stage 1 automated Gemini QA (`gemini-decision-2`):**
   ```bash
   python scripts/qa_decision.py work/<slug>/audit/gate3_sheet.png --gate gate3 --ledger work/<slug>/cost_ledger.json
   ```
3. **Cold-context visual review (`video-qa-reviewer`):**
   Invoke `video-qa-reviewer` passing ONLY `gate3_sheet.png`, `gate3_seams.png`, and `audit_motion.json`.
   - Check every 4-frame transition seam strip for glitches, blank WebGL frames, or clipped text.
   - If `VERDICT: FAIL`, fix the reported defects and re-render (max 2 repair cycles).
4. **Rights & budget final audit:** Invoke `rights-and-slop-auditor` on `beatsheet.json`, `rights_manifest.json`, and `cost_ledger.json`.

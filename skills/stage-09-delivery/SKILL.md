---
name: stage-09-delivery
description: Stage 9 of Viral Shorts Studio. Packages the approved master MP4, extracted thumbnail, SRT subtitles, AI disclosure metadata, rights manifest, cost ledger, and SHA-256 checksums into dist/<slug>/.
---

# Stage 09 — Final Packaging & Delivery

1. **Run packager:**
   ```bash
   python scripts/package_delivery.py <slug> work/<slug>/out_master.mp4 \
     -o dist \
     --srt work/<slug>/audio/captions.srt \
     --rights work/<slug>/rights_manifest.json \
     --ledger work/<slug>/cost_ledger.json \
     --style <active_style> \
     --title "<video title>"
   ```
2. **Verify bundle contents in `dist/<slug>/`:**
   - `<slug>.mp4` (`1080x1920`, `yuv420p`, `48 kHz` AAC, `+faststart`)
   - `thumbnail.jpg`
   - `<slug>.srt`
   - `metadata.json` (with `ai_disclosure` flags populated for YouTube, TikTok, Instagram)
   - `rights_manifest.json`
   - `cost_ledger.json`
   - `SHA256SUMS.txt`
3. **Report to user:** Share final file path, exact duration, Gate 3 verdict, total Gemini API spend from `cost_ledger.json`, and platform AI disclosure reminder.

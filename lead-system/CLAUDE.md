# Lead discovery for Shree Jalaram Vatika 2 (Beltarodi, Nagpur)

Goal: find genuine apartment buyers organically (no ads), store them in the Google Sheet "Beltarodi Lead Sheet", move them to site visits.
Project facts come ONLY from `../Project_Knowledge_Base.md` (the builder brochure). No price, availability or possession date is known; never invent them.

## Workflow
1. User gives public posts/enquiries (pasted text, URL, or channel + what they saw). Do not scrape logged-in/private pages.
2. For each: `python3 lead_engine.py add --channel "<channel>" --url <url> --handle <public name> --text "<post>"`
   - add `--enquiry` if the person contacted us directly; `--content-ref` for which reel/video/page; `--phone X --consent` ONLY if they gave consent.
   - Channels: Without content = Facebook group, Facebook public post, Property portal, Reddit, Quora, LinkedIn, Referral partner, Local community. With content = Instagram, Facebook page, YouTube Shorts, SEO / Google search, Google Business Profile.
3. The tool parses BHK/budget/location/timeline/ICP, scores intent (High>=70, Medium 40-69, Low<40), marks sellers/ads as genuine_buyer=N, blocks duplicates, and drafts a reply. Review it; if wrong, fix by editing leads.csv or re-running with `--force`.
4. `python3 lead_engine.py export-new` -> `new_leads_<date>.csv`; user imports it into the Sheet's Leads tab (File > Import > Append to current sheet). Dashboards (Dash_Without / Dash_With) update from the Leads tab. The Sheet is the master for stage changes (user edits `stage`).

## Rules
- Only public posts or messages people sent us. No private contact scraping, no unsolicited DMs: reply publicly, move to WhatsApp only after they respond. No bulk messaging.
- Disclose we are a channel partner; include MahaRERA PM1190002600808; say images are representative.
- Never fabricate leads or intent. If a post is ambiguous, mark genuine_buyer=N or intent Low and say why.
- Focus on qualified enquiries and site visits, not post counts.

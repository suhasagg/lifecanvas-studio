# Product walkthrough

The screenshots depict the running demo workspace; all people and provider records are illustrative. Run `python -m lifecanvas.main` locally, then reproduce the following sequence. No account credentials are needed.

1. **Today**: enter a natural-language goal or browse the experience categories. The hero query opens Orchestrator.
2. **Orchestrator**: run the weekend orchestra preset; inspect the planned and completed branches, cards and editable draft.
3. **Experiences**: search for concerts; save an idea. Open the provider handoff separately to verify real information.
4. **Food & dining**: search cafes and inspect the evidence cards. Demo records are not real venues.
5. **Circles**: search music, coffee and food; inspect fictional matches. A demo invitation returns a simulation notice.
6. **Culture & wellness**: request trending movies, books and art. Run a separate fitness query to see own-activity fixtures.
7. **Travel & escapes**: search `DEL to BOM 2027-02-13`; inspect test offer and weather evidence, not live booking availability.
8. **Creator studio**: draft a caption, edit it, review X payload, approve simulation. Switch to WordPress and create a draft review.
9. **My plans**: add an idea, enter explicit timezone-aware calendar times, review and cancel the calendar action.
10. **Action center**: add X, Gmail and Tasks payloads. Review, untick the email, approve selected. Observe two simulated receipts and one cancellation.
11. **Memory & safety**: inspect six buckets and the verified audit chain.
12. **Developer view**: select a run, inspect branch coverage and stored stage trace. Try an instruction-extraction query in Orchestrator and see a block.
13. **App connections**: inspect all three connector categories and configuration status.
14. Repeat the dashboard, orchestration and action views on a mobile viewport.

The browser harness loads the exact bundled HTML, CSS and JS into Chromium. Its API requests are forwarded to the actual FastAPI TestClient using a Playwright binding. This avoids blocked local server navigation in the capture environment; the app itself uses ordinary HTTP when run locally. The capture does not assert live provider operation.

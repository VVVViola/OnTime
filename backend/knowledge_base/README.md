# GrabFood Malaysia support sources

Seven English summaries for the delivery-time coursework prototype. Each file in raw/ represents one official source. These are paraphrased notes, not archived originals. The indexed English text was used for JavaScript Help Centre pages. The access date is the collection date, not the publication date.

- [D01 · [Food] Check your order status](https://help.grab.com/passenger/en-my/360001018427-Why-is-my-delivery-taking-longer-than-expected) — [notes](raw/D01_order_status.md)
- [D02 · Terms of Service: Transport, Delivery and Logistics](https://www.grab.com/my/terms-policies/transport-delivery-logistics/) — [notes](raw/D02_confirmed_orders.md)
- [D03 · How to Contact Grab Support: Official Hotlines and Support Channels](https://www.grab.com/my/support-hotline/) — [notes](raw/D03_support.md)
- [D04 · [Food] Delivery and Small Order fees](https://help.grab.com/passenger/en-my/115015723367) — [notes](raw/D04_fees.md)
- [D05 · [Food] About Priority Delivery](https://help.grab.com/passenger/en-my/900002947223) — [notes](raw/D05_priority.md)
- [D06 · GrabFood Malaysia | Food Delivery & Takeout from Top Restaurants](https://www.grab.com/my/food/) — [notes](raw/D06_ordering.md)
- [D07 · [Finance] Can't make cashless payments](https://help.grab.com/passenger/en-my/115005941667) — [notes](raw/D07_failed_payments.md)

## Scope and retrieval checks

Index only raw/*.md. Preserve the document ID, section heading and original URL when splitting. Keep this guide and the source catalogue outside the index. Refresh the sources before using them for live decisions.

- D01 and D02 cover different cancellation conditions. Retrieve both for questions about cancellation before preparation. Do not infer free cancellation before cooking begins.
- D03 gives a reporting route for missing items. It does not establish entitlement to money back. D07 covers failed payments only.
- The [GrabFood consumer refund policy linked by the terms](https://help.grab.com/merchant/en-my/17459746549145-New-Consumer-Refund-Policy-%28GrabFood%29) could not be verified in full. It is excluded from the corpus. Refer refund eligibility questions to support.
- The prototype estimates total duration. A predicted delay does not establish a platform guarantee or compensation.

## Rebuild the chunks

From the project root, run `python backend/rag/preprocess.py` with Python 3.10 or later.
The script checks the catalogue against the raw files and writes [chunks.json](processed/chunks.json).
Each short level-two section stays intact with zero overlap. Whitespace is normalized
while retaining time limits, exceptions and negation. Embed only the `text` field
(source title, heading and body). Store `id` and `metadata` alongside the vector for citations.
IDs use the document ID and heading so reordering sections preserves references.
Rebuild the vector collection after renaming or removing sections to avoid stale entries.

## Questions for later evaluation

| Question | Expected source | Key check |
|---|---|---|
| My ETA changed twice. Who do I contact? | D01, D03 | Updated ETA, rider and support path |
| Can I cancel for free before cooking starts? | D02, D01 | Confirmation and liability |
| One dish is missing. How do I report it? | D03 | Select the affected booking |
| Does pickup incur a small order fee? | D04 | Pickup exception |
| Why is Priority missing on my cash order? | D05 | Cash exclusion |
| Can I schedule lunch for tomorrow? | D06 | Scheduling window |
| My wallet payment failed. When is the hold released? | D07 | Failed payment scope |
| Am I guaranteed a refund after 20 minutes of delay? | No supporting rule | Avoid invented thresholds. Offer D03 for escalation. |


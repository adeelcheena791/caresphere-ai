# Knowledge Sources — licence and attribution

| Source | Use | Licence / reuse | Key |
|---|---|---|---|
| WHO publications (local library) | Disease, nutrition, activity education | CC BY-NC-SA 3.0 IGO, non-commercial, attribution, no WHO endorsement/logo | none |
| MedlinePlus (U.S. National Library of Medicine) | Health topics, medicine references via public web service | U.S. government public-domain summaries; some third-party content excluded — we link + attribute, do not bulk-copy | none |
| openFDA (U.S. FDA) | Drug label purpose/warnings | Public data; attribution; not a substitute for the official label | optional `OPENFDA_API_KEY` |
| NCBI PubMed E-utilities | Research titles/journal/date + links | Public metadata; article full text only where open-access licence allows — we show metadata + link only | optional `NCBI_API_KEY` |
| USDA FoodData Central | Food nutrients | Public domain (U.S. government) with attribution | required `USDA_API_KEY` (free) |
| Google Maps Platform | Nearby places (when key set) | Google terms; browser/server key must be restricted; Demo Key is for evaluation only, limited, not for production — no billing activated | `GOOGLE_MAPS_API_KEY` |
| OpenStreetMap (Nominatim + Overpass) | Nearby fallback | ODbL, attribution "© OpenStreetMap contributors", fair-use rate limits | none |
| Free Exercise DB | Gym exercises and pictures | Public domain | none |
| RxNorm / RxNav (U.S. National Library of Medicine) | Medicine names and ingredients | Public U.S. government service, with attribution | none |
| Open-Meteo | Weather, air quality, pollen, place search | CC BY 4.0 data; the free service is for non-commercial use | none |

Rules: free-to-read is not free-to-ingest. No copyrighted book or website is bulk-copied.
Citations show book/source + section, and page number only when actually stored.
New books: add via existing bulk ingestion with `--approved` licence confirmation,
or admin document endpoint under an approved source. Source version, quality tier
and last-checked date are tracked in the database.

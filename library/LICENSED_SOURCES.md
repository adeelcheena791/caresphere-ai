# CareSphere Licensed Medical Library — Checked Starter List
Date checked: 11 Dec 2026. Rule: verify each document's own copyright page before ingestion. No pirated books.

## Tier A — Usable now for non-commercial research prototype (with attribution)

### 1. WHO publications
- Licence: CC BY-NC-SA 3.0 IGO for WHO publications; copy/translate/adapt for non-commercial use with WHO citation; no WHO logo, no endorsement suggestion; adaptations share-alike; translation disclaimer required.
- Best for: diabetes, hypertension, dengue, TB, asthma, maternal health, mental health (mhGAP), nutrition, first aid.
- Source: https://www.who.int/copyright
- Ingest label: source-name "World Health Organization", licence "CC BY-NC-SA 3.0 IGO"

### 2. CDC (US)
- Most CDC website content is public domain (US government work). Conditions: attribute CDC, non-endorsement disclaimer, do not change substantive content, state material is free on CDC website. Some images/third-party material restricted — check each item.
- Best for: dengue, diabetes, asthma, infectious diseases, prevention.
- Ingest label: source-name "CDC", licence "Public domain (US gov) with attribution"

### 3. MedlinePlus / NLM (US)
- Public domain: Health Topics summaries, lab test information, magazine article text, FAQs — reproduce/redistribute with credit "Source: MedlinePlus, National Library of Medicine".
- NOT usable: A.D.A.M. Medical Encyclopedia, ASHP drug information, Natural Medicines herbal info, most images — copyrighted, permission needed.
- Best for: plain-language patient topics in English/Spanish.
- Ingest label: source-name "MedlinePlus (NLM)", licence "Public domain summaries only"

### 4. NHS England Digital content
- Open Government Licence: copy/adapt for any purpose including commercial, with attribution "Information from NHS England, licensed under the current version of the Open Government Licence". Logos/trademarks excluded; refresh cached content regularly.
- Note: this check covered NHS England Digital terms; verify the specific NHS page terms before ingesting patient-condition pages.
- Ingest label: source-name "NHS England", licence "Open Government Licence"

## Tier B — Permission first, do not ingest yet

### Hesperian — Where There Is No Doctor
- Open Copyright: non-commercial copy/adapt with credit, BUT permission required for digital format use. Our RAG is digital — email permissions@hesperian.org first.
- Very valuable for South Asian community health if permission granted.

### OpenStax Anatomy & Physiology
- Current OpenStax terms state the book may not be ingested into LLMs/generative AI without prior written permission, despite CC licensing history. Park until permission.

### MSF Clinical Guidelines
- All rights reserved; no reproduction/translation/adaptation without prior permission. Park / request permission.

## Tier C — Caution

### StatPearls (NCBI Bookshelf)
- CC BY-NC-ND 4.0: distribute unchanged, non-commercial, with credit. NoDerivatives makes chunking/reformatting legally risky for RAG. Park for now; revisit with legal clarity.

## Starter pack plan (first 20 documents)
1. WHO fact sheets/guidelines: diabetes, hypertension, dengue, asthma, TB, depression, nutrition, maternal health
2. CDC pages: dengue, diabetes basics, asthma basics
3. MedlinePlus summaries: diabetes, asthma, hypertension, dengue, fever
4. NHS pages (after page-level terms check): diabetes, asthma, high blood pressure

Each document record must store: title, publisher, URL, licence, version/date, language, synthetic=false.
Translations we create must carry required disclaimers (WHO) and be labelled as our translation.

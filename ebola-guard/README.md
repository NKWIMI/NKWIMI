# Ebola Guard — Ebola screening app with a RAG health assistant

![retrieval top-5](https://img.shields.io/badge/retrieval%20top--5-100%25-brightgreen)
![off-topic detection](https://img.shields.io/badge/off--topic%20detection-100%25-brightgreen)

> 🔒 **The source code is private.** This page describes the project and its results. Access to the code is available on request: contact me through my GitHub profile.

A cross-platform Flutter app (Android, iOS-ready) for people in the DR Congo. It helps them **check symptoms and exposure, learn prevention, and find a treatment centre**. It is a screening and information tool, never a diagnostic device: only a lab test can detect Ebola.

## Features

- **Symptom and exposure screening.** An offline, rule-based checklist that follows the CDC/WHO logic: exposure in the last 21 days plus compatible symptoms means isolate and call for help.
- **AI health assistant with official sources (RAG).** Before answering, the backend searches a library of official WHO and CDC documents, and Claude answers from those passages with numbered sources the user can open. Strict safety rules: no diagnosis, red flags always escalated, replies in the user's language, and a rule-based alert when someone describes their own danger signs.
- **Voice assistant.** Speak a question and hear the answer, using the phone's built-in speech engines.
- **Learn about Ebola.** 7 prevention lessons, facts and myths (offline), videos from WHO, Global Health Media and SAWBO, and trusted links.
- **Ebola map.** Affected areas and treatment centres (OpenStreetMap, with an offline list). Every centre shows "Call before you go"; the app never reads the user's location.
- **Emergency contacts.** One-tap call to the hotline.
- **6 languages:** English, French, Lingala, Kikongo, Tshiluba and Swahili.

## How it works

```
Phone app ──HTTPS──▶ backend (/api/chat) ──▶ search WHO/CDC library ──▶ Claude API (answer + citations)
   │ offline: screening, lessons, map list and call buttons work without internet
```

- **App:** Flutter / Dart.
- **Backend:** Node.js / Express, deployed with Docker on Render. It holds the API key, never logs message content, and rate-limits requests.
- **Retrieval:** hybrid search (BM25 keywords + multilingual embeddings, `multilingual-e5-small` run locally) over ~220-word passages from 6 official WHO/CDC documents. The 5 best passages go to Claude as search results with citations turned on.
- **Tests:** automated backend tests run on every push with GitHub Actions; app tests check the screening rules and that every language has all safety-critical texts.

## Results — how well the assistant finds the right source

Measured on 40 test questions in 4 languages (English, French, Lingala, Swahili), using hybrid search over 67 passages from 6 official WHO/CDC documents.

| What is measured | Result |
|---|---|
| Right source in the top 5 results | **100%** (34/34) |
| Right source ranked first | **94%** (32/34) |
| Mean reciprocal rank (MRR) | **0.966** |
| Top-5 hit rate by language | EN 23/23 · FR 7/7 · LN 2/2 · SW 2/2 |
| Danger signs flagged (urgent / emergency) | **100%** (4/4) |
| False alarms on normal questions | **0%** (0/36) |
| Off-topic questions recognised | **100%** (3/3) |

**Fixed with the help of this evaluation:** a French off-topic question ("Quel est le prix du bitcoin aujourd'hui ?") used to be matched to a WHO passage, because common French words such as *quel* and *aujourd'hui* were treated as keywords. Adding them to the ignored-word list raised off-topic detection from 67% (2/3) to 100% (3/3), with no change to the other scores. Two tests now guard against this.

## Safety by design

- Presented as screening and information only, never "detection" or "diagnosis".
- Danger signs always lead to the hotline and treatment centres.
- Translations in Lingala, Kikongo and Tshiluba are marked beta until reviewed by native-speaking health workers.

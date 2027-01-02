<h1 align="center">Hi, I'm Grevi Nkwimi Bilangoma 👋</h1>
<h3 align="center">Software Developer · M.S. in Applied Artificial Intelligence (Hanyang University ERICA)</h3>

<p align="center">
  <a href="https://www.linkedin.com/in/nkwimi-grevi-b64510351"><img src="https://img.shields.io/badge/LinkedIn-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white" alt="LinkedIn"/></a>
  <a href="https://orcid.org/0009-0008-9836-5863"><img src="https://img.shields.io/badge/ORCID-A6CE39?style=for-the-badge&logo=orcid&logoColor=white" alt="ORCID"/></a>
  <a href="mailto:grevi91nkwimi@gmail.com"><img src="https://img.shields.io/badge/Email-D14836?style=for-the-badge&logo=gmail&logoColor=white" alt="Email"/></a>
  <img src="https://img.shields.io/badge/Based%20in-South%20Korea-blue?style=for-the-badge" alt="Location"/>
</p>

---

### 🧑‍💻 About me

- 🌍 Software developer from the **DR Congo**, now based in **South Korea**
- 🎓 **M.S. in Applied Artificial Intelligence** (Digital Innovation), Hanyang University ERICA — **GPA 4.0/4.5**, KOICA full scholarship
- 💼 Web application developer at **PROCLADE Congo** since 2021 (Python / Django)
- 📄 Co-author of **11 research papers** (8 peer-reviewed, incl. *Scientific African* and 2 IEEE conference papers) in computer vision, predictive modelling and explainable AI (XAI)
- 👨‍🏫 University teaching assistant in programming, software engineering and databases since 2017
- 🔭 Open to **software developer / AI engineer** roles worldwide: based in Korea, open to relocation and remote work
- 🤖 I build **AI applications end to end**: a tomato quality-inspection web app with a CNN I trained, and a health app whose assistant answers from official WHO/CDC documents (**RAG**) with cited sources
- 🌱 Currently learning: running AI in production at scale (monitoring, CI/CD) and publishing apps on Google Play
- 🗣️ French (native) · English (professional) · Korean (basic)

---

### 🚀 Featured projects

#### 🩺 [Ebola Guard](https://github.com/NKWIMI/NKWIMI/tree/main/ebola-guard) — Health app with a RAG AI assistant (Android)
*Mobile health project · 2026*

An Android app that helps people in the DR Congo **check symptoms and exposure, learn prevention, and find the nearest treatment centre**. It is a screening and information tool, not a diagnostic device.

- **Flutter / Dart** app with a guided risk check that gives clear next steps (urgent cases are sent to the hotline and treatment centres)
- **AI assistant with RAG**: before answering, a **Node.js / Express** backend searches 6 official **WHO/CDC** documents with **hybrid search** (BM25 keywords + multilingual embeddings), then the **Claude API** answers from those passages with **clickable citations**
- Text and **voice chat** (speech-to-text and text-to-speech), plus rule-based **danger-sign alerts**
- **Measured results** on 40 test questions in 4 languages: right source in the top 5 for **100%**, ranked first for **94%**; all danger signs flagged with **no false alarms** ([details](https://github.com/NKWIMI/NKWIMI/tree/main/ebola-guard#results--how-well-the-assistant-finds-the-right-source))
- **6 languages**: French, English, Swahili, **Lingala, Kikongo and Tshiluba**
- **Outbreak map** (OpenStreetMap), lessons, myth-vs-fact quiz and trusted videos
- 49 automated backend tests run on every push (**GitHub Actions**); backend deployed with **Docker** on Render; Android APK v1.2

#### 🍅 [TomatoGrade](https://tomatograde.onrender.com) — Tomato quality inspection with AI
*Computer vision project · 2026 · private repository*

A web app that grades tomatoes as **fresh or rotten** from a photo and **shows why**, building on my research on tomato quality grading.

- **PyTorch**: fine-tuned a **MobileNetV3** CNN by transfer learning on **1,986 real tomato photos** (Google Colab GPU)
- **FastAPI** web app: single and batch grading, **Grad-CAM** heatmaps explaining each decision, a "needs review" flag when the model is unsure
- **Not-a-tomato check**: a general ImageNet model rejects screenshots, logos and documents before grading (all 20 test images rejected, 396 of 397 real tomatoes accepted). Photos unlike the training data are graded but sent to review (**Mahalanobis** distance on the CNN features)
- **Human review loop**: flagged photos go to a review queue where a person confirms or corrects the grade. The dashboard measures the model against reviewers (agreement, confusion table), and the corrected photos export as a ready-to-train dataset
- Inspection history in **SQLite** with CSV export, and a quality dashboard
- 40 automated tests with **pytest** on every push (**GitHub Actions**); deployed with **Docker** on Render
- 🌐 [Live demo](https://tomatograde.onrender.com) (the first visit can take up to a minute to start)

#### 🏗️ [ModuMat](https://modumat.onrender.com) — Explainable AI material recommendation for modular construction
*Research prototype · based on my PhD research plan · 2026 · private repository*

A web app that helps off-site (modular) construction teams **choose the material system for each part of a module** (walls, floors, roofs, structural frame) and **explains why**, with every number traceable.

- **Multi-agent design**: five specialist agents (cost, sustainability, structural, compliance & durability, supply chain) evaluate 17 factory-built systems and veto what they cannot accept. A coordinator ranks the rest with **weighted multi-criteria scoring**, marks the **Pareto front**, shows how much each agent concedes, and tests whether the winner survives changes in priorities
- **Agents that talk to each other and to the user**: after each run, agents defend their favourite system, propose compromises and object with their own figures before the coordinator concludes. The user can also question a single agent, for example *what would make you accept W4?* → *raise the module mass limit to at least 20.4 t*. Rule-based, so every figure comes from the calculations
- **Built-in assistant** that fills in the form from a plain description (*"floor in Kinshasa, 60 min fire, low carbon"*) and explains the result
- **Korean steel carbon data** taken from Korean manufacturers' published environmental declarations (**EPDs**); the other values are indicative
- Metrics derived from each system's layers (mass, **embodied carbon A1–A3**, biogenic carbon, cost, **U-value**) for 4 regions: South Korea, DR Congo, Europe and North America
- Optional **Claude API** agents: a reasoning agent explains the decision, and a **number checker** flags any figure that is not in the data; a **vision agent** reads requirements from uploaded drawings and spec sheets, validating every value and quoting its source
- **FastAPI** + **Pydantic** backend; plain HTML/JavaScript front end with image upload and a **printable A4 report** (executive summary, trade-offs, sign-off block); interface in **English, French and Korean**
- 95 automated tests with **pytest**, including live end-to-end tests against the running server, on every push (**GitHub Actions**); deployed with **Docker** on Render behind a sign-in page
- 🌐 [Live demo](https://modumat.onrender.com) (access on request; the first visit can take up to a minute to start)

#### 🎥 MoveSight — Live video activity recognition and movement prediction
*Computer vision project · 2026 · private repository*

A **Django** web app that watches live video (browser webcam, IP/RTSP, USB cameras or files), follows every person, says what each one is doing (standing, walking, running, cycling, sitting, lying down, a possible fall) with **the reason for each label**, and predicts where they will be over the next two seconds.

- **YOLO11 pose** (17 keypoints per person) plus **YOLO11** object detection for bicycles and motorcycles, on **PyTorch**; video input with **OpenCV**
- **Kalman filter** tracking with **Hungarian matching** (SciPy) keeps a stable ID per person; forecasts at 0.5–2 s drawn with uncertainty circles
- Explainable activity rules from speed, step rate and body angles; events log and possible-fall alerts
- **Benchmarked on public datasets** with the same pipeline as a live camera: 21 of 30 indoor falls flagged (UR Fall Detection), 84% of frames agree on lying vs upright; weaker on HMDB51 film footage, the baseline a learned classifier should beat
- 45 automated tests (**pytest** + Django) on synthetic people with a fake detector, on every push (**GitHub Actions**)

#### 📞 [AegisPulse Global](https://aegispulse-global.onrender.com) — AI command center for customer calls, emails and visits
*AI / speech & mobile project · 2026 · private repository*

A **Django** web app that **captures every customer call and business email automatically**, turns it into text, fills in who contacted the company and what they need, and lets a team of AI agents decide the next step, in **English, Korean and French**.

- **Multi-company**: each partner company signs in with its own CEO and secretary accounts and sees only its own data (secretaries cannot delete, deletions go to a recycle bin); a platform super admin oversees all companies
- **Automatic email capture (IMAP)**: the CEO links the company mailbox once; a background worker reads new emails every minute (read-only, nothing marked as read), turns each one into an Inbox case and matches it to the right partner company. Mailbox passwords are encrypted (Fernet), and only public mail servers on ports 993/143 are allowed
- **Native Android app (Kotlin)**, about 75 KB with no third-party libraries: the full app plus automatic call capture and in-app updates. After each call it sends the Samsung call recording with the number and contact from the call log. **WhatsApp and KakaoTalk** calls, which cannot be recorded, are detected from their notifications and the phone asks for a 30-second voice summary; staff can mark any call as personal so it is never sent. Phones connect when staff sign in, with a per-phone key stored as a SHA-256 hash, and show a live status light
- **Installable on laptops and iPhones (PWA)**: works offline, saves new records and call recordings on the device and syncs them when the connection returns; iPhones are guided to *Add to Home Screen* instead of the Android file
- **Browser Call Listener**: energy-based voice detection with an adaptive noise floor starts recording when a conversation begins and stops after a period of silence, then uploads the call
- **Speech-to-text on our own server** with **Whisper** (faster-whisper, CPU int8), language detection limited to Korean, English and French; extracts caller name, company and phone number, including **Korean numbers spoken in words**
- **Multi-agent pipeline**: collector, classifier, sentiment & urgency, advisor and follow-up scheduler. Each case gets a domain, type, urgency, customer mood, recommended action and scheduled follow-ups; optional **Claude API** enrichment
- **Explainable AI (XAI)**: every case shows *why* the AI chose its summary, urgency and next steps. The explanations are **glass-box by design** (the decisions come from transparent rules, so the explanation is the actual reasoning, not an approximation like LIME or SHAP):
  - **evidence attribution**: the exact words behind each decision (topic, type, mood, urgency) are recorded and **highlighted in the transcript**, with a per-topic score chart and the runner-up topic
  - **rule tracing**: each urgency rule that fired is listed (e.g. *complaint → at least Medium*, *two urgent words → Critical*), plus the reply deadline it sets
  - **counterfactual explanations**: what would change the urgency (e.g. *it would become High if the customer used an urgent word*)
  - **extractive-summary rationale**: why each sentence was kept (business words, a request, a date or an amount) and how many were dropped as small talk
  - **step-by-step plan justification**: the reason for each recommended next step (apology because it is a complaint, phone because the customer called, billing steps because of the words *invoice*, *refund*)
  - **speech-recognition confidence**: per-segment confidence from Whisper's average log-probability (exp(avg_logprob)) marks badly heard parts in red, click to replay; language-detection probabilities are shown
  - an overall **high / medium / low confidence** badge with its reasons; when the Claude API writes the text, the page says so and keeps the rule-based evidence for checking
- **Ask AI**: staff ask about cases, follow-ups and partners by text or voice on every page; answers are read-only and limited to their own company
- **Measured AI accuracy**: staff confirm or correct the AI's answers, and an **Explainable Boosting Machine (EBM)** learns urgency from those checks. It only advises until it has enough checked cases and beats the current rules
- Executive dashboard (**Chart.js**) with background video, a print-ready **executive brief** (A4 PDF), business-rescue diagnostics with a 0–100 failure-risk score and a multilingual ad studio. All AI output is stored in all three languages
- Built-in **user manual** in English, Korean and French with screenshots and downloadable PDFs
- 117 automated tests (Django); tested end to end on an Android emulator and in live use on Samsung Galaxy phones; deployed on **Render** (Gunicorn, persistent disk) behind a sign-in page
- 🌐 [Live demo](https://aegispulse-global.onrender.com) (access on request)

#### ⛓️ [BlockLand](https://blockland-y7xe.onrender.com) — Blockchain-Based Land Registration System
*Master's thesis · Hanyang University ERICA · 2025–2026 · built alone · private repository*

A web application that keeps land records **transparent and tamper-resistant**, to help reduce land ownership conflicts in the DR Congo.

- Designed and built end to end, from requirements analysis to a working, publicly hosted prototype
- **Django (Python)** backend and web interface: parcel registration, ownership transfers approved by both parties, parcel freezing, printable land certificates with QR codes, admin dashboard, block explorer
- **Solidity** smart contract (`LandRegistry.sol`) built and deployed with **Hardhat**, connected through **Web3.py**: a local Ethereum chain for development and the **Sepolia** test network for the live demo
- Hosted for free on **Render**, with **PostgreSQL** on **Neon**; each user gets their own wallet, funded automatically with test ETH
- Available in 5 languages: English, French, Korean, Chinese and Swahili
- Documents on **IPFS** (Pinata) with file hashes recorded on-chain; metadata copy in **CouchDB**; AI-assisted document checks (**OpenCV**, Tesseract OCR)
- **Built-in assistant** in all 5 languages that answers questions about the app and links to the right page
- 159 automated tests (142 for the web app, 17 for the smart contract) on every push (**GitHub Actions**)
- 🌐 [Live demo](https://blockland-y7xe.onrender.com) (Sepolia test network; the first visit can take up to a minute to start)

#### 💬 Lisolo — Messaging app for the DR Congo (in development)
*Mobile & backend project · 2026 · private repository until the first public test*

A messaging app in the spirit of WhatsApp, WeChat and KakaoTalk, designed for how people in the DR Congo communicate: phone-number sign-up, weak networks, low data and local languages. *Lisolo* means "conversation" in Lingala.

**Technologies:** Node.js 20 · Express · Socket.IO · PostgreSQL · Redis · JWT · Docker Compose · Flutter / Dart (http, socket_io_client, shared_preferences, uuid)

**✅ Done so far**
- Project structure, roadmap and architecture documents
- **Backend API**: phone sign-in with one-time codes (printed in the terminal during development) and **JWT** tokens, built for DRC numbers (+243); REST endpoints for conversations and messages
- **Real-time messaging** with Socket.IO (new message, delivered, read, typing) and a **PostgreSQL** schema with duplicate-safe messages (each message carries a client ID)
- **Flutter app** skeleton (Android first): login, conversation list and chat screens, with an **offline queue** that resends messages when the network comes back
- Local setup with **Docker Compose**
- **End-to-end tests** of the full sign-in → chat flow against a real PostgreSQL (embedded) and Socket.IO: one-time codes, lockout after 5 wrong codes, real-time delivery, duplicate-safe retries and access control, on every push (**GitHub Actions**)

**🔜 Before going public**
- Tests for the Flutter app (offline queue, screens)
- Connect a real SMS provider for codes (e.g. Africa's Talking or Twilio) and add user profiles (name, photo)
- French and Lingala interface, then Swahili, Kikongo, Tshiluba and English
- Push notifications (Firebase), compressed photos, voice notes and group chats
- Security review, privacy policy and terms (DRC personal-data law), name check, hosting, and a first test with 10–20 users

---

### 🛠️ Tech stack

**Languages**
<p>
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/C%23-512BD4?style=flat-square&logo=dotnet&logoColor=white"/>
  <img src="https://img.shields.io/badge/Java-ED8B00?style=flat-square&logo=openjdk&logoColor=white"/>
  <img src="https://img.shields.io/badge/VB.NET-5C2D91?style=flat-square&logo=dotnet&logoColor=white"/>
  <img src="https://img.shields.io/badge/JavaScript-F7DF1E?style=flat-square&logo=javascript&logoColor=black"/>
  <img src="https://img.shields.io/badge/Dart-0175C2?style=flat-square&logo=dart&logoColor=white"/>
  <img src="https://img.shields.io/badge/Solidity-363636?style=flat-square&logo=solidity&logoColor=white"/>
  <img src="https://img.shields.io/badge/SQL-4479A1?style=flat-square&logo=databricks&logoColor=white"/>
</p>

**Mobile**
<p>
  <img src="https://img.shields.io/badge/Flutter-02569B?style=flat-square&logo=flutter&logoColor=white"/>
  <img src="https://img.shields.io/badge/Android-3DDC84?style=flat-square&logo=android&logoColor=white"/>
</p>

**Web**
<p>
  <img src="https://img.shields.io/badge/Django-092E20?style=flat-square&logo=django&logoColor=white"/>
  <img src="https://img.shields.io/badge/HTML5-E34F26?style=flat-square&logo=html5&logoColor=white"/>
  <img src="https://img.shields.io/badge/CSS3-1572B6?style=flat-square&logo=css3&logoColor=white"/>
  <img src="https://img.shields.io/badge/Node.js-339933?style=flat-square&logo=nodedotjs&logoColor=white"/>
  <img src="https://img.shields.io/badge/Express-000000?style=flat-square&logo=express&logoColor=white"/>
  <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white"/>
</p>

**Data & AI**
<p>
  <img src="https://img.shields.io/badge/PyTorch-EE4C2C?style=flat-square&logo=pytorch&logoColor=white"/>
  <img src="https://img.shields.io/badge/TensorFlow-FF6F00?style=flat-square&logo=tensorflow&logoColor=white"/>
  <img src="https://img.shields.io/badge/Pandas-150458?style=flat-square&logo=pandas&logoColor=white"/>
  <img src="https://img.shields.io/badge/NumPy-013243?style=flat-square&logo=numpy&logoColor=white"/>
  <img src="https://img.shields.io/badge/Matplotlib-11557C?style=flat-square"/>
  <img src="https://img.shields.io/badge/Seaborn-4C72B0?style=flat-square"/>
  <img src="https://img.shields.io/badge/OpenCV-5C3EE8?style=flat-square&logo=opencv&logoColor=white"/>
  <img src="https://img.shields.io/badge/Power%20BI-F2C811?style=flat-square&logo=powerbi&logoColor=black"/>
  <img src="https://img.shields.io/badge/Claude%20API-D97757?style=flat-square&logo=anthropic&logoColor=white"/>
  <img src="https://img.shields.io/badge/Hugging%20Face-FFD21E?style=flat-square&logo=huggingface&logoColor=black"/>
  <img src="https://img.shields.io/badge/RAG-6E40C9?style=flat-square"/>
  <img src="https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white"/>
</p>

**Databases**
<p>
  <img src="https://img.shields.io/badge/SQL%20Server-CC2927?style=flat-square&logo=microsoftsqlserver&logoColor=white"/>
  <img src="https://img.shields.io/badge/MySQL-4479A1?style=flat-square&logo=mysql&logoColor=white"/>
  <img src="https://img.shields.io/badge/CouchDB-E42528?style=flat-square&logo=apachecouchdb&logoColor=white"/>
  <img src="https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white"/>
</p>

**Blockchain**
<p>
  <img src="https://img.shields.io/badge/Ethereum-3C3C3D?style=flat-square&logo=ethereum&logoColor=white"/>
  <img src="https://img.shields.io/badge/Web3.py-F16822?style=flat-square&logo=web3dotjs&logoColor=white"/>
  <img src="https://img.shields.io/badge/Ganache-E4A663?style=flat-square"/>
  <img src="https://img.shields.io/badge/Hardhat-FFF100?style=flat-square&logo=hardhat&logoColor=black"/>
  <img src="https://img.shields.io/badge/IPFS-65C2CB?style=flat-square&logo=ipfs&logoColor=white"/>
</p>

**Modelling & analysis:** StarUML · JMerise · SmartPLS

---

### 📚 Research (co-author)

**Peer-reviewed**

- **An Explainable Hybrid GraphRAG Framework for Diabetes Risk Stratification** — *IEEE WiMob 2026* · DOI: [10.1109/WiMob70978.2026.11778003](https://doi.org/10.1109/WiMob70978.2026.11778003)
- **A Cost-Aware Comparative Study of Deep Learning Models for Industrial Tomato Quality Grading** — *Scientific African* (Elsevier), 2026 · DOI: [10.1016/j.sciaf.2026.e03454](https://doi.org/10.1016/j.sciaf.2026.e03454)
- Strengthening Electoral Trust in the DRC: Evidence from a Multimodal Biometric and RFID Voting Prototype — *Journal of Cultural Analysis and Social Change*, 2026 · DOI: [10.64753/jcasc.v11i1.4758](https://doi.org/10.64753/jcasc.v11i1.4758)
- AI-Powered Early Warning Systems for Resource-Constrained Schools: A Lightweight Machine Learning Framework for Predicting Student Performance — *IEEE GCET 2025* · DOI: [10.1109/gcet68529.2025.11450684](https://doi.org/10.1109/gcet68529.2025.11450684)
- Enhancing the Robustness of Computer Vision Models to Adversarial Perturbations Using Multi-Scale Attention Mechanisms — *IJISRT*, 2025 · DOI: [10.38124/ijisrt/25apr2118](https://doi.org/10.38124/ijisrt/25apr2118)
- AI-Generated Sneaker Detection: Leveraging GANs and CNNs for Image Classification — *IJISRT*, 2025 · DOI: [10.38124/ijisrt/25apr1963](https://doi.org/10.38124/ijisrt/25apr1963)
- Explainable AI (XAI) for Obesity Prediction: An Optimized MLP Approach with SHAP Interpretability — *IJISRT*, 2025 · DOI: [10.38124/ijisrt/25apr1962](https://doi.org/10.38124/ijisrt/25apr1962)
- Multi-Model Optimization for Telecom Churn Prediction — *IJFMR*, 2025 · DOI: [10.36948/ijfmr.2025.v07i02.41263](https://doi.org/10.36948/ijfmr.2025.v07i02.41263)

**Preprints**

- Deep Learning-Enhanced Automatic License Plate Recognition: A CNN-Based Framework for Real-Time Traffic Management — *Zenodo*, 2025 · DOI: [10.5281/zenodo.15657392](https://doi.org/10.5281/zenodo.15657392)
- A Hybrid Approach to Vehicle Price Prediction: Combining PCA and Supervised Learning — *Zenodo*, 2025 · DOI: [10.5281/zenodo.15657326](https://doi.org/10.5281/zenodo.15657326)
- Contrasting Classical and Symbolic Approaches to Classification in Data Warehousing Systems — *Zenodo*, 2025 · DOI: [10.5281/zenodo.15657368](https://doi.org/10.5281/zenodo.15657368)

📖 Full list on [ORCID](https://orcid.org/0009-0008-9836-5863)

---

### 🏅 Certificates

| Certificate | Issuer | Date |
|---|---|---|
| Smart Contract Engineer | Udemy | Jan 2025 |
| AI Engineer | Udemy | May 2025 |
| Data Science and Machine Learning | Udemy | May 2025 |
| Advanced Django Web Development | Udemy | Jul 2025 |

---

### 📊 GitHub stats

<p align="center">
  <img height="165" src="https://github-readme-stats.vercel.app/api?username=NKWIMI&show_icons=true&hide_border=true&count_private=true" alt="GitHub stats"/>
  <img height="165" src="https://github-readme-stats.vercel.app/api/top-langs/?username=NKWIMI&layout=compact&hide_border=true" alt="Top languages"/>
</p>

---

<p align="center"><i>"Building software that solves real problems — from Kinshasa to Seoul."</i></p>

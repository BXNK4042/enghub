# EngHub — Design Thinking Document

> **Project:** EngHub (Software Studio Course Project)  
> **Reference:** [enghub_description.md](./enghub_description.md)

---

## 1. Empathize

### Target Users

1. **Primary — Self-Directed University Learner (18–24)**
   - Watches English tutorials, tech talks, and short-form clips on YouTube, TikTok, and Facebook to improve listening comprehension.
   - Wants authentic, real-world English rather than scripted textbook audio.
2. **Secondary — Casual Daily Learner / Exam Prepper**
   - Uses short breaks (5–15 minutes) to squeeze in English listening practice for IELTS/TOEIC or workplace fluency.
   - Drops off quickly if a platform feels like homework or requires heavy setup.

### Observed Pain Points

- **Algorithmic distraction & language leakage:** Native feeds on YouTube, TikTok, and Facebook constantly mix in local-language content, clickbait, and unrelated entertainment, breaking English immersion.
- **Fragmented sources:** Good English learning videos are scattered across three different platforms with different UIs, bookmarking systems, and discovery flows.
- **Passive consumption (illusion of learning):** Learners watch videos end-to-end without testing whether they actually understood key ideas, vocabulary, or nuances.
- **High friction for active recall:** Turning a real-world video into comprehension questions manually is tedious, so learners rarely do it.
- **Forced-quiz fatigue:** Traditional e-learning platforms lock progression behind mandatory quizzes, making casual viewing feel like a chore.

### Empathy Map (Primary Learner)

| Dimension | Observations |
| --- | --- |
| **Says** | "I watch English videos every day, but I still freeze when listening to fast speakers." / "I open YouTube to practice English and end up watching Thai memes 5 minutes later." |
| **Thinks** | "Am I actually improving, or just killing time?" / "I wish I could check if I understood that clip without opening another app." |
| **Does** | Switches between YouTube, Facebook, and TikTok; turns on auto-captions; rewinds fast segments; rarely writes notes or self-tests. |
| **Feels** | Motivated at the start of a session, distracted mid-session, and unsure of real progress afterward. |

---

## 2. Define

### Point of View (POV) Statement

> **A self-directed English learner** needs **a distraction-free, English-only video feed with instant, optional comprehension checks** because **mainstream social platforms break immersion with non-English content and encourage passive watching without active recall**.

### Problem Statement

Learners who rely on YouTube, Facebook, and TikTok for English listening practice face two competing failures: social platforms offer engaging, authentic content but dilute immersion and lack comprehension testing, while traditional learning apps offer exercises but feel rigid and disconnected from real-world media.

### How Might We (HMW) Questions

1. **HMW** bring English-only videos from YouTube, Facebook, and TikTok into one familiar streaming experience without non-English clutter?
2. **HMW** turn any aggregated video into a structured comprehension check in a single click?
3. **HMW** support active recall while keeping practice strictly optional so casual browsing stays enjoyable?
4. **HMW** help learners verify what they missed in fast or accented speech using transcripts?

### Scope & Guardrails

- **In Scope:** Strictly English-language videos aggregated across YouTube, Facebook, and TikTok; familiar streaming-grid browsing; automated audio transcription; on-demand LLM quiz generation; optional quiz taking with immediate feedback.
- **Out of Scope (for MVP):** Non-English or bilingual content, user-uploaded video hosting, mandatory course progression, grammar drills disconnected from video content.

---

## 3. Ideate

### Solution Concept: EngHub

EngHub combines a **centralized, English-only video aggregation feed** with an **auto-transcription + one-click LLM quiz pipeline**. Users browse and watch videos in a familiar streaming layout, and whenever they want to test their understanding, they click once to generate a comprehension quiz grounded in that video's transcript.

### Mapping Features to HMWs

| HMW | Feature | How It Solves the Problem |
| --- | --- | --- |
| HMW #1 (Unified English-only feed) | **Curated Video Feed** | Aggregates verified English-only videos from YouTube, Facebook, and TikTok into a single searchable, categorized streaming grid. |
| HMW #4 (Verify missed speech) | **Auto-Transcription** | Automatically extracts transcripts from aggregated videos so learners can read along or review tricky lines. |
| HMW #2 (One-click testing) | **One-Click AI Quiz Generation** | Sends the video's transcript to an LLM to produce relevant multiple-choice / comprehension questions on demand. |
| HMW #3 (Keep it low-friction) | **Optional Practice Flow** | Quiz generation is strictly opt-in—learners can watch passively or switch into active recall whenever they choose. |

### Feature Prioritization (MoSCoW — MVP)

- **Must Have**
  - English-only curated video feed (supporting links/embeds from YouTube, Facebook, TikTok)
  - Search bar and topic/category filtering
  - Video watch page with extracted transcript view
  - One-click LLM quiz generation from transcript + interactive scoring/explanations
- **Should Have**
  - Source platform badge (YouTube / Facebook / TikTok) and video duration indicator
  - Difficulty or topic tags (e.g., Tutorials, Daily Conversation, Tech, Listening Prep)
  - Retry / regenerate quiz option
- **Could Have**
  - Saved/bookmarked videos and past quiz history
  - Clickable transcript lines synced to video timestamps
  - Vocabulary highlight from transcript
- **Won't Have (MVP)**
  - Non-English content or multi-language UI
  - Native video hosting / transcoding infrastructure
  - Social comments, leaderboards, or gamified streaks

---

## 4. Prototype

### Core User Flow

```text
[Browse / Search Feed]
        │
        ▼
[Select English Video] ──► [Watch Video + Optional Transcript]
                                     │
                     ┌───────────────┴───────────────┐
                     ▼                               ▼
           [Keep Browsing]                [Click "Generate Quiz"]
          (Passive immersion)                        │
                                                     ▼
                                     [LLM Generates Questions from Transcript]
                                                     │
                                                     ▼
                                     [Take Quiz & View Instant Explanations]
```

### Key Screens & Information Architecture

1. **Home / Discovery Feed (`/`)**
   - Top header with pill search bar and navigation categories.
   - Trending / topic filter pills (e.g., All, Tutorials, Pronunciation, Tech, Short Clips).
   - High-contrast dark media-grid (`16:9` thumbnails, duration badge, title, source/uploader metadata) designed for fast visual scanning and distraction-free viewing.
2. **Watch & Practice Page (`/watch/[id]`)**
   - Embedded video player (YouTube / Facebook / TikTok source).
   - Collapsible/tabbed **Transcript** panel for checking unclear speech.
   - Prominent **Generate Quiz** CTA button (optional—never blocks playback).
3. **Interactive Quiz Panel**
   - Displays LLM-generated comprehension questions grounded in the video transcript.
   - Instant answer checking with brief explanations referencing what was said in the video.
   - Option to retake or return directly to the feed.

### High-Level Technical Prototype Sketch

- **Frontend:** Next.js (App Router) + React + TypeScript + Tailwind CSS.
- **Aggregation Layer:** Curated catalog storing video metadata (source platform, URL/embed ID, title, duration, category, verified English flag).
- **Transcription Pipeline:** Fetches existing English captions or runs speech-to-text on the video audio, caching the resulting transcript per video.
- **Quiz Generation API:** Server endpoint that prompts an LLM with the cached transcript and returns structured JSON (questions, choices, correct answer, explanation).

---

## 5. Test

### Validation Goals

Before expanding features, validate three core assumptions with target users:
1. **Immersion:** Does a strictly English-only aggregated feed feel noticeably less distracting than YouTube/TikTok/Facebook?
2. **Friction:** Can a first-time user go from landing on the homepage to completing a generated quiz in under 2 minutes without instructions?
3. **Quiz Quality:** Do learners find the LLM-generated questions accurate, grounded in the video, and genuinely helpful for listening comprehension?

### Usability Testing Plan

- **Participants:** 5–8 university students (mix of intermediate and upper-intermediate English learners).
- **Method:** Moderated 15-minute think-aloud sessions on the interactive prototype.
- **Core Test Tasks:**
  1. Find an English video on a topic of interest using search or category pills.
  2. Watch a short segment and check a phrase in the transcript.
  3. Trigger **One-Click AI Quiz Generation**, answer the questions, and review feedback.
  4. Decide whether to take another quiz or return to browsing.

### Success Metrics

| Metric | Target |
| --- | --- |
| Task completion rate (find → watch → generate quiz → submit) | ≥ 90% without assistance |
| Quiz generation wait time (perceived responsiveness) | ≤ 5 seconds (with clear loading state) |
| Quiz relevance rating (1–5 scale, grounded in video content) | ≥ 4.0 / 5.0 |
| Opt-in quiz engagement during free exploration | ≥ 50% of watched videos |

### Iteration Loop

Findings from testing feed directly back into earlier stages:
- **Noisy or inaccurate transcripts** → refine caption-fetching priority or add transcript cleanup before LLM prompting.
- **Questions too easy or too generic** → adjust prompt engineering (focus on main ideas, speaker intent, and specific details from the transcript).
- **Feed feels sparse or hard to filter** → iterate on category pills, duration filters, and source-platform badges.

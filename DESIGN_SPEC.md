# DESIGN_SPEC.md — Zotero Audio Mentor / My PhD Corner
*Human-Crafted Editorial UI Standard — No AI Slop*

---

## 1. DOMAIN AESTHETIC & PALETTE (Anti-AI-Slop)

### Color System — Restrained, High-Trust, Editorial

| Token | Light Mode | Dark Mode | Usage |
|-------|------------|-----------|-------|
| **Surface** | `#FFFFFF` / `#FAFAF9` | `#0E1116` / `#161B22` | Page backgrounds, card surfaces |
| **Surface Elevated** | `#F8FAFC` / `#F1F5F9` | `#111726` / `#172033` | Modals, drawers, dropdowns |
| **Border / Hairline** | `#E2E8F0` / `#CBD5E1` | `#1F2937` / `#2D3748` | 1px borders, dividers — **never heavy shadows** |
| **Text Primary** | `#0F172A` | `#F8FAFC` | Headlines, body copy |
| **Text Secondary** | `#475569` | `#94A3B8` | Subtitles, metadata, labels |
| **Text Muted** | `#94A3B8` | `#64748B` | Placeholders, timestamps, helper text |
| **Brand Primary** | `#059669` (Emerald-600) | `#10B981` (Emerald-400) | **Single deliberate brand color** — CTAs, active states, accents |
| **Brand Muted** | `#ECFDF5` / `#D1FAE5` | `#064E3B` / `#065F46` | Badges, backgrounds for brand elements |
| **Accent Scholar** | `#4F46E5` (Indigo-600) | `#818CF8` (Indigo-400) | **Single muted accent** — secondary actions, conference/engine identifiers |
| **Accent Scholar Muted** | `#EEF2FF` / `#E0E7FF` | `#1E1B4B` / `#312E81` | Conference cards, scholar badges |
| **Critical/Warning** | `#BE123C` (Rose-700) | `#FB7185` (Rose-400) | Reviewer #2, destructive actions |
| **Warning Muted** | `#FFF1F2` / `#FFE4E6` | `#4C0519` / `#9F1239` | Reviewer warnings |
| **Success** | `#059669` | `#34D399` | Success states, checkmarks |
| **Amber** | `#D97706` | `#FBBF24` | Countdown timers, resume pills |

**STRICT BANS:**
- ❌ Flat `#000000` black voids — use `#0E1116` / `#161B22` rich charcoal instead
- ❌ Neon/purple-blue gradients on text or primary surfaces
- ❌ Gratuitous glassmorphism (`backdrop-filter` only on modals/drawers, never navbars)
- ❌ Sparkle icons (`✨`, Lucide `Sparkles`) anywhere
- ❌ Decorative pill badges above every heading
- ❌ Generic 3-column icon-in-a-circle feature grids
- ❌ Emojis in UI controls (nav, buttons, form labels) — only in illustrative contexts
- ❌ AI buzzwords: "Supercharge", "Revolutionize", "Seamless", "Unlock", "Effortless"

---

## 2. TYPOGRAPHY & COPY DISCIPLINE

### Font Pairing (Intentional)
| Role | Font | Weights | Usage |
|------|------|---------|-------|
| **Display / Headlines** | `Newsreader` (Editorial Serif) | 400, 500, 600 | H1–H3, hero headlines, paper titles |
| **UI / Body** | `Inter` (Clean Sans-Serif) | 300, 400, 500, 600, 700, 800 | All UI text, buttons, forms, navigation |
| **Code / Math / Data** | `JetBrains Mono` | 400, 500, 600, 700 | Timestamps, metrics, code blocks, formulas, tabular numbers |

### Rules
- **`tabular-nums`** on ALL metrics, dates, prices, durations, counters
- **Real Copy Only** — Every CTA button starts with a clear action verb:
  - ✅ "Read Prospectus", "Explore Programmes", "Request Access", "Scout Conferences"
  - ❌ "Get Started", "Learn More", "Click Here", "Supercharge Your Research"
- **Never repeat labels** — No `THINK (THINK)`, no badge text = button text
- **Line heights**: Display 1.15–1.2, Body 1.6–1.65, UI 1.4–1.5
- **Letter-spacing**: Display `-0.01em` to `-0.02em`, UI `0` to `0.01em`

---

## 3. HEADER & NAVIGATION CONTRACT (Non-Negotiable)

| Property | Requirement |
|----------|-------------|
| **Height** | 64px–80px (single horizontal row, vertically centered) |
| **Layout** | Left: Brand + max 5–6 nav links (1–2 words each) | Right: max 1–2 action buttons |
| **Link Wrapping** | **NEVER** — Every `nav a, nav button` has `whitespace-nowrap` |
| **Max Nav Links** | 5–6 concise top-level links |
| **Right Actions** | 1–2 clean buttons — **never** cards, badges, icon boxes inside navbar |
| **Announcement Bar** | If used: max 1 line, subtle contrast, never duplicates navbar text |
| **Responsive** | Mobile: drawer/hamburger; Desktop: horizontal row |

### Current Nav Structure (to standardize across all pages)
```
Left Cluster:     [PhD Corner] [Conferences] [Audio Reader] [Digital Twin]
Right Actions:    [Upload PDF] [Sync Zotero] [Settings ⚙️]
```

---

## 4. HERO & SECTION COMPOSITION CONTRACT

### Hero Structure
- **Never** float plain text in an empty solid-color rectangle
- **Intentional structure**: 2-column split (copy left, structured visual/editorial card right) OR refined editorial layout with subtle grid/surface depth
- **Strict Axis Alignment**: Eyebrow, H1, lead paragraph, CTA button row MUST share exact same left alignment axis (or intentional center axis)
- **Contrast Floor**: Every button, badge, link meets WCAG AA (4.5:1 text, 3:1 large text/controls)
- **No dark text on dark backgrounds**

### Section Rhythm
- Vertical spacing scale: `py-8 sm:py-12 lg:py-16` for major sections
- Card gaps: `gap-6` (desktop), `gap-4` (mobile)
- Container max-width: `max-w-7xl` (1280px) with `px-4 sm:px-6 lg:px-8`

---

## 5. COMPONENT STANDARDS

### Buttons
| Variant | Style | Usage |
|---------|-------|-------|
| **Primary** | `bg-gradient-to-r from-brand-600 to-emerald-500 hover:from-brand-500 hover:to-emerald-400 text-white` | Main CTAs |
| **Secondary** | `bg-dark-850 hover:bg-dark-800 text-slate-300 border border-dark-700` (dark) / `bg-slate-100 hover:bg-slate-200 text-slate-700 border border-slate-200` (light) | Secondary actions |
| **Ghost** | `text-slate-400 hover:text-white bg-transparent` (dark) / `text-slate-600 hover:text-slate-900` (light) | Tertiary, nav links |
| **Destructive** | `bg-rose-600 hover:bg-rose-500 text-white` | Delete, remove |

**All buttons**: `rounded-xl`, `px-4 py-2` (sm), `px-6 py-3` (lg), `font-semibold`, `transition`, `active:scale-95`

### Cards
- **Surface**: `bg-white` (light) / `bg-dark-900` (dark) with `border border-slate-200` / `border-dark-800`
- **Hover**: `hover:border-brand-500/50` (subtle) + `hover:shadow-md`
- **Radius**: `rounded-2xl` (standard), `rounded-3xl` (featured)
- **Padding**: `p-6` (standard), `p-8` (featured)

### Forms
- Inputs: `bg-white border border-slate-200 focus:ring-2 focus:ring-brand-500 focus:border-brand-500 rounded-xl px-4 py-3`
- Labels: `text-xs font-bold uppercase tracking-wider text-slate-700 mb-1.5`
- Selects: Same as inputs

### Tables
- `border-collapse`, `divide-y divide-slate-200/60`
- Header: `bg-slate-50 text-[11px] font-mono uppercase text-slate-500`
- Cells: `py-3 px-4 text-xs`

---

## 6. PAGE-SPECIFIC SPECIFICATIONS

### A. `/` — Home Page (My PhD Corner)
**Purpose**: Landing page — Command center entry point for all 7 engines
**Layout**: Single-column centered hero → 2-card grid (Engine 01, 02) → 2-card grid (Engine 03, 04) → 2-card grid (Engine 05, 06) → Full-width featured card (Engine 07) → 4-step workflow strip
**Hero**: Centered, editorial — "Make Your PhD Journey Easy, Simple & Smooth"
**CTA**: "Open Library & Audio" (Primary) → `/app`

### B. `/app` — Zotero Audio Mentor (Paper Reader Studio)
**Purpose**: Core workspace — Upload PDFs, sync Zotero, listen to audio briefings
**Layout**: Sticky header → Metrics HUD → Filter/Search toolbar → Papers grid/list → Persistent audio player bar (footer)
**Key Components**:
- Metrics strip: Papers count, Audio briefings ready, Listening time
- Filter tabs: All / Audio Ready / Pending / Has PDF
- View modes: Grid / Table
- Paper cards: Status badge, title, authors, year, PDF/audio indicators, actions
- Persistent player: Waveform, title, playback controls, scrubber, speed, chapters, sleep timer, volume, download, close

### C. `/agent` — PhD Digital Twin & Executive Co-Pilot
**Purpose**: Autonomous agent — Apply to grants/labs, chat with twin, view dispatch history
**Layout**: Hero persona header → Studio tabs (Apply, History, Suggestions, Brain, Chat) → Panel content
**Tabs**: Horizontal segmented control, scrollable on mobile
**Apply Panel**: Mode selector (Grant/Lab) → Opportunity form → Check & Proceed review console → Generated dossier
**Chat Panel**: Fixed-height chat window with quick-prompt chips

### D. `/conferences` — Conference & Event Scout
**Purpose**: Discover academic venues, doctoral consortiums, travel grants
**Layout**: Hero with search → Filter bar (checkboxes + dropdowns) → Results grid (3-col desktop)
**Cards**: Acronym + CORE ranking, dates/location, doctoral consortium badge, travel grant badge, CFP link, watchlist star

### E. `/radar` — Research Gap & Novelty Radar
**Purpose**: Validate research novelty, find SOTA gaps
**Layout**: Hero → Mode tabs (PDF Upload / Manual Topic) → Form → Results (Novelty score, SOTA, Competitors, Gaps, Roadmap, Chat)

### F. `/reviewer` — Reviewer #2 Simulator
**Purpose**: Stress-test papers before submission
**Layout**: Hero → Mode tabs (PDF Upload / Manual Abstract) → Form → Results (Verdict, Copy-paste fixes, Weaknesses, Questions, Action plan, Rebuttal, Full revised manuscript, Chat coach)

### G. `/grants` — Fellowship & Travel Grant Radar
**Purpose**: Match funding to research work + destination
**Layout**: Hero → Smart matcher (Research work + Destination) → Category chips → Results grid

### H. `/lab-connector` — Tech Summit & Industry Lab Connector
**Purpose**: Match research internships & tech summits to field + location
**Layout**: Hero → Smart matcher (Research work + Location) → Type chips → Results grid

---

## 7. RESPONSIVE BREAKPOINTS & BEHAVIOR

| Breakpoint | Width | Behavior |
|------------|-------|----------|
| **Mobile** | 390px | Single column, drawer nav, stacked cards, bottom player bar full-width |
| **Tablet** | 768px | 2-col grids, visible nav links, side-by-side forms |
| **Desktop** | 1024px | 3-col grids, full nav, hover states active |
| **Large** | 1440px | Max container 1280px, generous whitespace |

**Zero horizontal overflow at 390px** — mandatory

---

## 8. INTERACTION & MOTION

| Element | Duration | Easing |
|---------|----------|--------|
| Button hover/active | 150ms | ease-out |
| Card hover | 200ms | ease-out |
| Modal/drawer enter | 200ms | ease-out |
| Modal/drawer exit | 150ms | ease-in |
| Tab switch | 150ms | ease-out |
| Toast/notification | 200ms | ease-out |
| Audio player show/hide | 250ms | ease-out |

**Focus rings**: `focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2 focus-visible:ring-offset-dark-950` (dark) / `focus-visible:ring-offset-white` (light)

---

## 9. ACCESSIBILITY (WCAG AA Minimum)

- **Contrast**: 4.5:1 body text, 3:1 large text (18px+), 3:1 UI controls
- **Keyboard**: All interactive elements reachable, visible focus rings
- **ARIA**: Labels on icon-only buttons, `aria-expanded` on dropdowns, `aria-live` on toasts
- **Reduced motion**: Respect `prefers-reduced-motion`
- **Alt text**: All informative images

---

## 10. TECHNICAL STACK CONSTRAINTS

- **Frontend**: Static HTML + Tailwind CDN + Vanilla JS (no build step)
- **Backend**: FastAPI (Python) — serves HTML templates + JSON APIs
- **Database**: SQLite (local) / PostgreSQL (production)
- **PDF Processing**: PyMuPDF (fitz)
- **AI**: Gemini API (Flash 2.0) for all LLM tasks
- **TTS**: Microsoft Edge-TTS (free, no API key)
- **Deployment**: Vercel (serverless) or Docker

---

## 11. CURRENT STATE AUDIT — KNOWN ISSUES TO FIX

### Home Page (`home.html`)
- ❌ Nav has 8 links (exceeds 5–6 max) — consolidate
- ❌ "PhD Corner" brand link duplicates in nav
- ❌ Hero metrics strip uses emojis in labels (📚, 🎧, ⏱️) — remove from UI controls
- ❌ Featured cards use emojis as icons (🎓, 🌐, 🔬, ⚖️, 💰, 🚀, 🧠) — replace with SVG icons
- ❌ Card countdown badges use emoji + text mixing
- ❌ No strict left-axis alignment in hero (eyebrow, H1, subtitle, metrics)

### Audio Reader (`index.html`)
- ✅ Dark mode consistent
- ❌ Navbar overcrowded — 4 left links + 6 right actions (exceeds limits)
- ❌ Voice selector dropdown inside navbar (violates "no complex controls in navbar")
- ❌ "Shortcuts" button uses emoji (⌨️)
- ❌ Metrics strip uses emojis (📚, 🎧, ⏱️)
- ❌ Filter tabs use emojis (🎧, ⏳, 📄)
- ❌ Persistent player: sleep timer uses 🌙 emoji in button
- ❌ Chapter button uses 📑 emoji
- ❌ Player title area: mode badge + voice badge clutter

### Digital Twin (`agent.html`)
- ✅ Light mode consistent
- ❌ Nav has 7 links (exceeds 5–6)
- ❌ Hero uses emoji badges (⚡, 🔗)
- ❌ Tab labels use emojis (📝, 📜, 🎯, 🧠, 💬)
- ❌ Sync status box uses emojis (🔄, 🔑)
- ❌ Form labels use emojis (👤, 📜, 🔬, 💰, 🌟)

### Conference Scout (`conferences.html`)
- ❌ Nav has 7 links + watchlist + paper reader link (overcrowded)
- ❌ Filter checkboxes use emojis (🟢, 🎓, ✈️)
- ❌ Card badges use emojis (🎓, ✈️, 🟢)
- ❌ Watchlist button uses ⭐ emoji

### Radar (`radar.html`)
- ❌ Nav has 7 links
- ❌ Tab labels use emojis (📄, ✍️)
- ❌ Quick chips use emojis
- ❌ Chat uses NV emoji avatar

### Reviewer (`reviewer.html`)
- ❌ Nav has 7 links
- ❌ Tab labels use emojis (📄, ✍️)
- ❌ Suggestion cards use emojis (📝, 💡, 🛡️, ⚠️)
- ❌ Chat uses R2 emoji avatar

### Grants (`grants.html`)
- ❌ Nav has 7 links
- ❌ Category chips use emojis (✈️, 🎓, 🌍)
- ❌ Quick topic chips use emojis
- ❌ Card tags use emojis in badge text

### Lab Connector (`lab_connector.html`)
- ❌ Nav has 7 links
- ❌ Type chips use emojis (💼, 🌐)
- ❌ Quick field chips use emojis
- ❌ Card tags use emojis

---

## 12. IMPLEMENTATION PHASES

### Phase 1: Design Spec & System Tokens (This Document)
- [x] Create DESIGN_SPEC.md
- [ ] Define CSS custom properties for all tokens
- [ ] Create shared component snippets

### Phase 2: Navbar Standardization (All Pages)
- [ ] Reduce to 5 nav links max
- [ ] Remove all emojis from nav
- [ ] Enforce `whitespace-nowrap` on all links
- [ ] Move voice selector, shortcuts out of navbar
- [ ] Standardize right actions to 2 buttons max

### Phase 3: Hero & Layout Alignment
- [ ] Fix hero axis alignment on all pages
- [ ] Replace emoji icons with SVG
- [ ] Remove emojis from all UI controls
- [ ] Ensure WCAG AA contrast everywhere

### Phase 4: Component Cleanup
- [ ] Standardize card hover states
- [ ] Fix filter tabs (remove emojis, unify style)
- [ ] Clean up player bar (remove emojis, simplify)
- [ ] Standardize button variants

### Phase 5: Responsive & Mobile
- [ ] Test 390px zero overflow
- [ ] Mobile drawer nav implementation
- [ ] Touch targets 44×44 minimum

### Phase 6: Automated Quality Gates
- [ ] Playwright DOM defect scan
- [ ] Visual regression (1440×900, 390×844)
- [ ] Console error check
- [ ] Build/typecheck pass

---

## 13. HANDOFF PROTOCOL

At session end, update `HANDOFF.md` with:
1. **Completed**: Files changed, fixes applied
2. **Remaining**: Exact next tasks
3. **Audit Results**: Pass/fail status of DOM checks, build, screenshots
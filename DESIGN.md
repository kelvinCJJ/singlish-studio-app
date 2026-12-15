---
name: "Singlish Studio"
description: "A local reading room for listening to and labelling recorded meetings."
colors:
  ink: "#182b38"
  muted: "#58646b"
  shell: "#183946"
  ground: "#f6f4ee"
  paper: "#fffefa"
  accent: "#b64530"
  accent-hover: "#973b29"
  white: "#ffffff"
  line: "#dfdfd6"
  soft: "#efeee7"
  green: "#28796a"
  word-current: "#edd2ac"
  passage-active: "#edf0e7"
  review-ground: "#f6efdf"
  review-ink: "#875b21"
  processing-ground: "#eaf0e7"
  speaker-plum: "#8b4d83"
  speaker-blue: "#446bb1"
  speaker-ochre: "#916323"
  speaker-brick: "#a34739"
  speaker-olive: "#52633d"
  speaker-slate: "#3d7188"
  speaker-brown: "#795648"
typography:
  display:
    fontFamily: "Instrument Serif, serif"
    fontSize: "40px"
    fontWeight: 400
    lineHeight: 1.12
    letterSpacing: "-0.02em"
  headline:
    fontFamily: "DM Sans, sans-serif"
    fontSize: "17px"
    fontWeight: 600
    letterSpacing: "-0.02em"
  body:
    fontFamily: "DM Sans, sans-serif"
    fontSize: "14px"
    fontWeight: 400
  label:
    fontFamily: "DM Sans, sans-serif"
    fontSize: "12px"
    fontWeight: 550
  library-label:
    fontFamily: "DM Sans, sans-serif"
    fontSize: "12px"
    fontWeight: 650
    letterSpacing: "0.06em"
  transcript:
    fontFamily: "DM Sans, sans-serif"
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.8
rounded:
  word: "3px"
  tag: "4px"
  small-control: "5px"
  control: "6px"
  passage: "7px"
  timeline: "8px"
  circle: "50%"
spacing:
  "4": "4px"
  "6": "6px"
  "8": "8px"
  "10": "10px"
  "12": "12px"
  "14": "14px"
  "16": "16px"
  "18": "18px"
  "20": "20px"
  "24": "24px"
  "25": "25px"
  "28": "28px"
  "30": "30px"
  "32": "32px"
  "36": "36px"
components:
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.white}"
    typography: "{typography.label}"
    rounded: "{rounded.control}"
    padding: "8px 13px"
  button-primary-hover:
    backgroundColor: "{colors.accent-hover}"
  button-secondary:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.label}"
    rounded: "{rounded.control}"
    padding: "8px 13px"
  button-secondary-hover:
    backgroundColor: "{colors.soft}"
  button-subtle:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "8px 13px"
  button-import:
    backgroundColor: "#eef2e9"
    textColor: "{colors.shell}"
    rounded: "{rounded.control}"
    height: "42px"
  search-field:
    textColor: "{colors.ink}"
    typography: "{typography.label}"
    padding: "7px 0"
  library-navigation:
    backgroundColor: "{colors.shell}"
    rounded: "{rounded.control}"
    padding: "12px 11px"
  review-flag:
    backgroundColor: "{colors.review-ground}"
    textColor: "{colors.review-ink}"
    rounded: "{rounded.word}"
    padding: "2px 5px"
  processing-card:
    backgroundColor: "{colors.processing-ground}"
    rounded: "{rounded.passage}"
    padding: "18px 20px"
  speaker-profile:
    padding: "17px 0"
  passage-active:
    backgroundColor: "{colors.passage-active}"
    rounded: "{rounded.passage}"
    padding: "18px 12px 21px 0"
  word-current:
    backgroundColor: "{colors.word-current}"
    rounded: "{rounded.word}"
    padding: "2px 0"
---

# Design System: Singlish Studio

## Overview

**Creative North Star: "Civic reading room"**

A light document-style editor for recorded meetings. The deep ink-blue library frames an ivory workspace; quiet paper surfaces and a serif recording title give the transcript the character of a reading room. Listening, reading and identifying people receive the strongest hierarchy.

The visual signature connects the current word, active passage, speaker identity and audio position. Colour marks identity and playback state; it does not replace the names, timestamps or review labels.

**Key Characteristics:**
- Document-first reading density with a persistent audio transport.
- DM Sans interface and transcript, with Instrument Serif for the recording title and empty-state headlines.
- Restrained speaker colours, visible review labels and explicit local processing feedback.

## Colors

Warm paper neutrals support deep ink navigation, a tomato action accent and distinct speaker identities. The sidecar’s OKLCH ramps are generated previews, not application tokens. Frontmatter is the normative token source; `static/style.css` and the palette in `static/app.js` are the implementation evidence.

### Primary
- **Tomato** (`accent`): primary processing actions, focus outlines, caret, seek controls and played waveform; its darker hover supports action feedback.
- **Library Ink** (`shell`): recording library and the circular transport play control.

### Secondary
- **Speaker Teal** (`green`), **Plum**, **Blue**, **Ochre**, **Brick**, **Olive**, **Slate** and **Brown**: the eight ordered speaker accents. Matching pale avatar backgrounds are defined by the speaker palette in `static/app.js`. Unassigned speech uses muted ink. Identity is scoped to a transcription run.

### Neutral
- **Document Ink** (`ink`) and **Quiet Ink** (`muted`): reading text versus metadata and supporting instructions.
- **Ivory Ground** (`ground`), **Paper** (`paper`), **Soft Neutral** (`soft`) and **Hairline** (`line`): workspace, controls, hover surfaces and dividers. The transcript itself remains on the workspace background rather than a raised card.
- **Warm Word** (`word-current`), **Active Passage** (`passage-active`), **Review Ground / Ink**, and **Processing Ground**: purposeful playback, uncertainty and processing surfaces.

**The Reading Surface Rule.** Keep the workspace light and the transcript typographically dominant; reserve the dark shell for library navigation and playback controls.

**The Listening Link Rule.** Current-word and active-passage styling must correspond to the recording time, with speaker identity preserved in text.

## Typography

**Display Font:** locally served Instrument Serif, with serif fallback. **Body and Label Font:** locally served DM Sans variable font, with sans-serif fallback. No distinct monospace face; timestamps and keyboard hints use tabular numerals.

- **Display:** the recording title uses the frontmatter display role; it becomes (35px) at widths up to (1250px), then (31px) up to (760px). Empty-state headlines use Instrument Serif (30px).
- **Headline:** section headings use the headline role; the speaker panel heading is (15px).
- **Body:** the interface base uses the body role. Transcript prose uses the transcript role, with a maximum line length (70ch); it becomes (16px) up to (1250px), with line height (1.85) up to (760px), and (18px) at (1700px) and wider.
- **Label:** functional controls and metadata are (12px), with weights (400–650) according to emphasis. Library category labels alone use uppercase tracking. Recording names are (13px).

## Layout

A fixed library rail (224px) accompanies the main reading workspace. The topbar is (72px) high; workspace padding is (32px 36px), bounded by a maximum width (1660px). The review grid pairs flexible transcript width with a speaker panel (265px), separated by a gap (30px) and a thin vertical rule. Passage timestamps have a dedicated column (57px).

At widths up to (1250px), the library narrows to (196px), the speaker panel to (225px), and the review gap to (22px). At widths up to (1040px), speakers move to a toggleable right drawer. At widths up to (760px), the library becomes a toggleable left drawer, workspace side padding becomes (18px), and the topbar height becomes (62px). At (1700px) and wider, the speaker panel grows to (295px), with a gap (50px).

The fixed transport follows the library offset and reserves document bottom space. Its height is (92px), expanding to (118px) on small screens; small-screen transport uses two rows, with controls and identity above the seek track. The waveform is (66px) high, displayed at (54px) on small screens. Spacing is compact and content-led; the frontmatter lists reused observed steps rather than imposing a new scale.

## Elevation & Depth

The reading area uses tonal separation and hairline borders. The implementation does use restrained shadows for temporary UI: export menu (`0 6px 20px #18394612`), toast (`0 5px 20px #18394624`), speaker drawer (`-10px 0 30px #18394616`) and mobile library (`8px 0 30px #18394620`). The current word has a small baseline shadow (`0 1px 0 #c39c62`).

**The Flat Reading Rule.** Reading surfaces stay flat; shadows distinguish temporary overlays and feedback.

## Shapes

Small, gently rounded controls use the control token; tags and word highlights use tighter corners. Passage and processing surfaces share the passage radius; the timeline uses the timeline radius. Speaker avatars and the main play control are circular. Borders are generally (1px). Icons use inline line SVGs, normally (18px) with stroke width (1.6), with smaller variants where required. There are no photographic or ornamental image surfaces.

## Components

### Buttons
Compact, explicit actions. Standard buttons use (8px 13px) padding, minimum height (37px), and weight (550). The primary variant uses Tomato with white text; standard buttons use Paper and a Hairline border; subtle buttons have a transparent background. Import uses pale green against the dark library, minimum height (42px), and weight (650). Icon buttons are normally (34px) square; the main play button is a filled Library Ink circle (43px, or 37px on small screens).

Hover changes colour over (150ms ease). Disabled buttons use opacity (.45). Focus-visible uses a Tomato outline (2px), offset (4px). No transform animation is added. Reduced-motion disables transitions.

### Chips
Local-audio metadata uses a pale green label with a shield icon. The amber review flag explicitly says “Needs a listen”; it remains (12px) on mobile. These are informational labels, not toggle pills. Active speaker filtering uses a full-width pale strip with an explicit “Show everyone” action.

### Cards / Containers
The timeline is a low-contrast bordered surface. Processing uses a pale green bordered block, with a warm error variant and recovery action. Speaker profiles are divided rows, not floating cards. Helpful advice uses a small pale container. Use the Elevation section for temporary overlays only.

### Inputs / Fields
Transcript search is borderless and transparent, paired with a search icon and desktop shortcut hint. Speaker names edit inline using a transparent field whose bottom border appears on hover/focus. Correction textareas use Paper, a muted green border, padding (10px) and minimum height (110px); excerpt numeric fields and speaker selects use thin bordered controls. Focus uses the shared visible outline. Save feedback is presented in the topbar and toast.

### Transcription language and versions
The labelled native selector offers “English + Chinese (auto)” and “Singlish / English” before transcription and beside “Retranscribe” on ready recordings. It uses the existing label size (12px), Paper fill, Document Ink text, Hairline border, small-control radius (5px) and padding (8px); the label and action row wrap on narrow screens. Chinese transcript text uses the existing sans-serif fallback without a separate type system.

Retranscription creates a new version. Full recordings keep speaker names and the existing timeline; excerpts retain their earlier version and receive fresh diarization when transcribed in full. Supporting copy states that distinction. The speaker footer names the actual transcription engine and speaker-label engine used for the recording.

### Navigation
The dark library uses rounded recording rows, a tonal selected background and lighter metadata. Transcript filters use text tabs with a thin underline for the active state and a review count badge. At narrow widths, library and speaker panels become drawers; the document remains the primary surface.

### Linked transcript playback
Each passage pairs timestamp and play control with the speaker label and text. Hover or keyboard focus reveals Edit; Edit stays visible on mobile. Clicking a word seeks its source time. Active passage tint and current-word highlight track playback, with the current speaker named in the transport. Edited text plays as a passage rather than claiming word timing for the correction. Speaker sample playback stops at its selected interval. Waveform peaks and speaker lanes come from source data.

## Do's and Don'ts

### Do:
- **Do** preserve the light document-style editor and recorded-meeting context.
- **Do** keep functional labels at least 12px; use the observed responsive transcript sizes.
- **Do** link current-word, active-passage and speaker states to actual playback.
- **Do** use real audio and diarization data for the waveform and speaker intervals.
- **Do** retain visible keyboard focus and respect reduced-motion preferences.

### Don't:
- **Don't** add decorative shadows to the transcript or ordinary reading surfaces.
- **Don't** replace speaker names or review text with colour alone.
- **Don't** use the waveform as a decorative illustration.
- **Don't** hide passage editing from keyboard focus or mobile users.

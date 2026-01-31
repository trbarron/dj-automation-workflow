# Feature Specification: DJ Workflow Automation

**Feature Branch**: `001-dj-workflow-automation`
**Created**: 2025-01-28
**Status**: Draft
**Input**: User description: "Automate DJ workflow - mobile song submission, YouTube download, audio analysis, set organization, and mixing suggestions"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit Song from Phone (Priority: P1)

As a DJ, I want to quickly send a song name from my phone so that the system downloads it and adds it to my library without me needing to be at my computer.

**Why this priority**: This is the entry point for the entire workflow. Without the ability to easily submit songs on-the-go, the DJ would need to manually download and import songs, defeating the automation purpose.

**Independent Test**: Can be fully tested by submitting a song name via phone and verifying the MP3 appears in the library. Delivers immediate value by automating the tedious download process.

**Acceptance Scenarios**:

1. **Given** I have the service running and Discord bot online, **When** I message the bot "Daft Punk - Around the World", **Then** the bot acknowledges receipt and begins downloading the song
2. **Given** I submitted a song for download, **When** the download completes, **Then** I receive a notification confirming the song was added to my library
3. **Given** a song already exists in my library, **When** I submit the same song again, **Then** the system notifies me it already exists and skips the download

---

### User Story 2 - View Song Analysis (Priority: P2)

As a DJ, I want to see the BPM, key, and other musical properties of each song in my library so that I can make informed decisions about which songs work well together.

**Why this priority**: Analysis data is the foundation for all organization and mixing features. Without knowing BPM and key, grouping and ordering suggestions are impossible.

**Independent Test**: Can be fully tested by viewing a downloaded song's details and verifying BPM, key, and intensity are displayed. Delivers value by providing at-a-glance information for manual set planning.

**Acceptance Scenarios**:

1. **Given** a song has been downloaded, **When** I view my library, **Then** I see each song with its BPM, musical key, and intensity rating
2. **Given** a song is being analyzed, **When** analysis completes, **Then** the song's metadata is updated and visible in the library
3. **Given** I view a song's details, **When** I tap/click on it, **Then** I see expanded analysis including energy profile over time

---

### User Story 3 - Browse Library by BPM Groups (Priority: P3)

As a DJ, I want my songs automatically organized into BPM ranges so that I can quickly find songs that will mix well together tempo-wise.

**Why this priority**: BPM grouping is the most fundamental organizational scheme for DJs. Songs within similar BPM ranges can be mixed without significant tempo adjustment.

**Independent Test**: Can be fully tested by viewing the library in grouped view and verifying songs appear in correct BPM buckets. Delivers value by eliminating manual sorting and enabling faster set planning.

**Acceptance Scenarios**:

1. **Given** I have songs in my library, **When** I view the grouped library, **Then** songs are organized into BPM ranges (e.g., 120-125, 125-130, 130-135)
2. **Given** I'm browsing a BPM group, **When** I view the songs within it, **Then** songs are sorted by key compatibility (relative/parallel keys grouped together)
3. **Given** I want a different organization, **When** I switch to folder view, **Then** I see songs organized in folders by BPM range on my file system

---

### User Story 4 - Get Set Order Suggestions (Priority: P4)

As a DJ, I want the system to suggest an optimal order for a set of songs so that transitions between tracks are musically coherent (matching BPM and compatible keys).

**Why this priority**: This builds on the analysis and grouping to provide actionable mixing guidance. It's the bridge between organization and actual mixing.

**Independent Test**: Can be fully tested by selecting songs and requesting an order suggestion, then verifying the suggested order follows BPM progression and key compatibility rules.

**Acceptance Scenarios**:

1. **Given** I select multiple songs from my library, **When** I request a set order suggestion, **Then** the system returns an ordered list optimized for smooth transitions
2. **Given** I receive a suggested order, **When** I view the suggestion details, **Then** I see why each transition works (BPM difference, key relationship)
3. **Given** I don't like a suggested transition, **When** I mark two songs as "don't mix together", **Then** future suggestions respect this preference

---

### User Story 5 - Advanced Phrase Analysis (Priority: P5)

As a DJ, I want the system to detect song structure (intro, verse, chorus, buildup, drop) so that I can plan mix points at musically appropriate moments.

**Why this priority**: This is the "long-term goal" feature that enables intelligent mix point suggestions. It requires sophisticated analysis but dramatically improves mixing quality.

**Independent Test**: Can be fully tested by viewing a song's structure timeline and verifying detected sections match the actual song structure. Delivers value by identifying optimal mix-in and mix-out points.

**Acceptance Scenarios**:

1. **Given** a song has been analyzed, **When** I view its structure, **Then** I see a timeline marking intro, verses, choruses, buildups, and drops
2. **Given** I'm planning a mix between two songs, **When** I request mix point suggestions, **Then** the system suggests mixing out during outro/breakdown and mixing in during intro/buildup
3. **Given** the system detected sections incorrectly, **When** I manually adjust section markers, **Then** my corrections are saved and used for future suggestions

---

### Edge Cases

- What happens when YouTube doesn't have the requested song? System searches and presents top matches for user confirmation, or notifies "song not found"
- What happens when a song has variable BPM? System detects tempo changes and marks the song as "variable BPM" with range displayed
- What happens when audio analysis fails? Song is marked as "analysis pending" and user can retry or manually enter BPM/key
- What happens when the same song exists with different titles? System uses audio fingerprinting to detect duplicates regardless of title
- What happens during poor network connectivity? Download queue persists and retries automatically when connection restores
- What happens when network storage is unavailable? System queues operations locally and syncs when NAS reconnects; notifies user of storage issue
- What happens when Pi loses power mid-download? On restart, system resumes queue and re-downloads incomplete files
- What happens when Pi runs out of memory during analysis? System processes one song at a time and uses streaming/chunked analysis where possible

## Requirements *(mandatory)*

### Functional Requirements

**Song Submission & Download**
- **FR-001**: System MUST accept song requests via a Discord bot (users send song name as a message to the bot)
- **FR-002**: System MUST respond to Discord messages with status updates (received, downloading, complete, error)
- **FR-003**: System MUST search YouTube for the requested song and download the audio as MP3
- **FR-004**: System MUST notify the user when download completes or fails
- **FR-005**: System MUST detect and prevent duplicate downloads using audio fingerprinting
- **FR-006**: System MUST maintain a download queue and process requests sequentially

**Audio Analysis**
- **FR-007**: System MUST analyze each downloaded song to extract BPM (beats per minute)
- **FR-008**: System MUST analyze each song to detect musical key (e.g., A minor, C major)
- **FR-009**: System MUST calculate an intensity/energy rating for each song
- **FR-010**: System MUST generate an energy profile showing intensity over time
- **FR-011**: System MUST detect song structure sections (intro, verse, chorus, buildup, drop, outro)
- **FR-012**: System MUST identify phrase boundaries (typically 8, 16, or 32 bar segments)

**Library Organization**
- **FR-013**: System MUST organize songs into BPM range groups (5 BPM increments)
- **FR-014**: System MUST allow users to view songs grouped by key
- **FR-015**: System MUST create folder structure on disk organized by BPM range
- **FR-016**: System MUST persist all song metadata and analysis results

**Set Planning**
- **FR-017**: System MUST suggest song order for a selected set based on BPM progression and key compatibility
- **FR-018**: System MUST explain why each transition is recommended (BPM delta, key relationship)
- **FR-019**: System MUST allow users to mark song pairs as incompatible for mixing
- **FR-020**: System MUST suggest optimal mix points based on phrase and structure analysis

**System & Deployment**
- **FR-021**: System MUST start automatically when the Pi boots
- **FR-022**: System MUST save all downloaded files to configured network storage path
- **FR-023**: System MUST recover gracefully from power loss (resume queue on restart)
- **FR-024**: System MUST operate within 512MB RAM constraint (no loading full audio files into memory)
- **FR-025**: System MUST handle network storage disconnection by queuing operations locally

### Key Entities

- **Song**: A music track in the library. Attributes: title, artist, duration, source URL, local file path, download status, date added
- **AudioAnalysis**: Musical properties extracted from a song. Attributes: BPM (with confidence score), musical key, intensity rating (1-10), energy curve (time series), detected sections, phrase markers
- **Section**: A detected segment within a song. Attributes: type (intro/verse/chorus/buildup/drop/outro), start time, end time, energy level
- **Set**: A planned collection of songs for a DJ session. Attributes: name, song list, suggested order, user preferences
- **MixTransition**: A suggested transition between two songs. Attributes: song A, song B, recommended mix-out point, recommended mix-in point, compatibility score, reasoning

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can submit a song and have it downloaded and analyzed within 15 minutes of submission (accounting for Pi Zero 2 W processing constraints)
- **SC-002**: BPM detection accuracy is within ±1 BPM for 95% of songs with consistent tempo
- **SC-003**: Key detection accuracy matches manual identification for 90% of songs
- **SC-004**: Users can find songs by BPM range in under 10 seconds
- **SC-005**: Suggested set orders receive user approval (no manual reordering) for 70% of generated suggestions
- **SC-006**: Song structure detection correctly identifies major sections (drops, buildups) for 85% of electronic/dance music

## Deployment Constraints

**Target Hardware**: Raspberry Pi Zero 2 W
- Quad-core ARM Cortex-A53 @ 1GHz
- 512MB RAM
- WiFi connectivity
- Runs headless (no display)

**Storage**: Network-attached storage (NAS)
- Songs saved to network share, not local SD card
- Library accessible from other devices (DJ laptop, etc.)
- System must handle network latency and temporary disconnections gracefully

**Implications**:
- Audio analysis will be CPU-constrained; processing time expectations must account for limited compute
- Memory-efficient processing required (cannot load entire files into RAM)
- Service must start automatically on boot and recover from power loss
- Downloads and analysis can be queued and processed sequentially (not parallel)

## Assumptions

- Users have a stable home network for YouTube downloads and NAS access
- Primary music genre is electronic/dance music where BPM and phrase structure are well-defined
- Songs are stored on network storage and retrieved via DJ software on a separate machine
- Single-user system (no multi-user authentication required for MVP)
- YouTube is the primary source; other sources (Spotify, SoundCloud) may be added later
- Pi has reliable power supply (UPS or always-on)

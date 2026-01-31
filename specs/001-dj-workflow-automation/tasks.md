# Tasks: DJ Workflow Automation

**Input**: Design documents from `/specs/001-dj-workflow-automation/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Required per constitution (Quality First principle - TDD mandatory)

**Organization**: Tasks grouped by user story. P1-P3 implemented; P4-P5 deferred to future hardware.

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, US3 for user story tasks
- Exact file paths included

## Path Conventions

Single project structure:
- Source: `src/`
- Tests: `tests/`
- Deploy: `deploy/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and Python environment setup

- [x] T001 Create project directory structure per plan.md in src/, tests/, deploy/
- [x] T002 Create pyproject.toml with Python 3.11 and dependencies (py-cord, yt-dlp, aubio, pyacoustid, pytest, pytest-asyncio)
- [x] T003 [P] Create requirements.txt from pyproject.toml for Pi deployment
- [x] T004 [P] Configure ruff for linting in pyproject.toml
- [x] T005 [P] Create .gitignore for Python, venv, __pycache__, .env, *.db
- [x] T006 Create src/config.py with configuration dataclass (discord token, paths, db location)
- [x] T007 Create tests/conftest.py with shared pytest fixtures

**Checkpoint**: Project structure ready, dependencies defined

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that ALL user stories depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Database Layer

- [x] T008 Create src/models/__init__.py with package exports
- [x] T009 Create src/models/song.py with Song, AudioAnalysis, DownloadJob dataclasses and enums (SongStatus, JobStatus) per data-model.md
- [x] T010 Create src/db/__init__.py with package exports
- [x] T011 Create src/db/repository.py with SongRepository class (init_db, create_song, get_song, update_song, get_songs_by_status, get_songs_by_bpm_range)
- [x] T012 Create tests/unit/test_db/__init__.py
- [x] T013 Create tests/unit/test_db/test_repository.py with tests for SongRepository CRUD operations

### Queue Infrastructure

- [x] T014 Create src/queue/__init__.py with package exports
- [x] T015 Create src/queue/processor.py with QueueProcessor class (asyncio.Queue, task loop, job status updates)
- [x] T016 Create tests/unit/test_queue/__init__.py
- [x] T017 Create tests/unit/test_queue/test_processor.py with tests for queue processing

### Discord Bot Foundation

- [x] T018 Create src/bot/__init__.py with package exports
- [x] T019 Create src/bot/client.py with DJBot class extending discord.Bot (on_ready, on_message handlers)
- [x] T020 Create tests/unit/test_bot/__init__.py
- [x] T021 Create tests/unit/test_bot/test_client.py with tests for bot initialization and message handling

### Application Entry Point

- [x] T022 Create src/main.py with application startup (load config, init db, start bot, start queue processor)
- [x] T023 Create src/__init__.py with package version

**Checkpoint**: Foundation ready - database, queue, and bot skeleton operational

---

## Phase 3: User Story 1 - Submit Song from Phone (Priority: P1) 🎯 MVP

**Goal**: Send a song name via Discord, bot downloads from YouTube and saves to NAS

**Independent Test**: Message bot with "Daft Punk - Around the World" → MP3 appears in /mnt/music/processing/

### Tests for User Story 1

> **NOTE: Write tests FIRST, ensure they FAIL before implementation**

- [x] T024 [P] [US1] Create tests/unit/test_downloader/__init__.py
- [x] T025 [P] [US1] Create tests/unit/test_downloader/test_youtube.py with tests for YouTube search and download
- [x] T026 [P] [US1] Create tests/unit/test_analyzer/__init__.py
- [x] T027 [P] [US1] Create tests/unit/test_analyzer/test_fingerprint.py with tests for audio fingerprinting
- [x] T028 [US1] Create tests/integration/test_download_workflow.py with end-to-end download test (mocked YouTube)

### Implementation for User Story 1

- [x] T029 Create src/downloader/__init__.py with package exports
- [x] T030 [US1] Create src/downloader/youtube.py with YouTubeDownloader class (search, download, extract_info using yt-dlp)
- [x] T031 Create src/analyzer/__init__.py with package exports
- [x] T032 [US1] Create src/analyzer/fingerprint.py with Fingerprinter class (generate_fingerprint, compare_fingerprints using pyacoustid)
- [x] T033 [US1] Implement song request handler in src/bot/client.py (parse message, create DownloadJob, queue)
- [x] T034 [US1] Implement download job processor in src/queue/processor.py (search → download → save → update status)
- [x] T035 [US1] Implement duplicate detection in src/queue/processor.py using fingerprint comparison
- [x] T036 [US1] Add Discord status message updates in src/bot/client.py (🔍 → ⬇️ → ✅ or ❌)
- [x] T037 [US1] Add error handling and retry logic in src/downloader/youtube.py (3 retries on network error)

**Checkpoint**: User can message bot → song downloads to NAS. MVP functional!

---

## Phase 4: User Story 2 - View Song Analysis (Priority: P2)

**Goal**: See BPM, key, and intensity for each song in library

**Independent Test**: After download, !info shows BPM: 128, Key: Am, Energy: 7/10

### Tests for User Story 2

- [x] T038 [P] [US2] Create tests/unit/test_analyzer/test_bpm.py with tests for BPM detection
- [x] T039 [P] [US2] Create tests/unit/test_analyzer/test_key.py with tests for key detection
- [x] T040 [P] [US2] Create tests/unit/test_analyzer/test_energy.py with tests for energy calculation
- [x] T041 [US2] Create tests/integration/test_analysis_workflow.py with end-to-end analysis test

### Implementation for User Story 2

- [x] T042 [P] [US2] Create src/analyzer/bpm.py with BPMDetector class (detect_bpm using aubio, normalize to 60-180 range)
- [x] T043 [P] [US2] Create src/analyzer/key.py with KeyDetector class (detect_key using aubio pitch + Krumhansl-Schmuckler)
- [x] T044 [P] [US2] Create src/analyzer/energy.py with EnergyAnalyzer class (calculate_intensity, generate_energy_profile)
- [x] T045 [US2] Extend src/queue/processor.py to run analysis after download (status: analyzing → ready)
- [x] T046 [US2] Create src/db/repository.py method save_analysis() for AudioAnalysis entity
- [x] T047 [US2] Implement !info command in src/bot/commands.py showing song details with analysis
- [x] T048 [US2] Implement !library command in src/bot/commands.py showing recent songs with BPM/key
- [x] T049 [US2] Update Discord completion message to include analysis results (🎹 BPM: X | Key: Y | Energy: Z)

**Checkpoint**: Songs show BPM, key, energy. User can query library.

---

## Phase 5: User Story 3 - Browse Library by BPM Groups (Priority: P3)

**Goal**: Songs organized into BPM folders, browsable via Discord commands

**Independent Test**: !bpm 125-130 returns list of songs in that range; files exist in /mnt/music/125-130/

### Tests for User Story 3

- [x] T050 [P] [US3] Create tests/unit/test_organizer/__init__.py
- [x] T051 [P] [US3] Create tests/unit/test_organizer/test_folders.py with tests for BPM folder organization
- [x] T052 [US3] Create tests/integration/test_organization_workflow.py with folder creation/move test

### Implementation for User Story 3

- [x] T053 Create src/organizer/__init__.py with package exports
- [x] T054 [US3] Create src/organizer/folders.py with FolderOrganizer class (get_bpm_folder, move_to_bpm_folder, sanitize_filename)
- [x] T055 [US3] Extend src/queue/processor.py to move file to BPM folder after analysis
- [x] T056 [US3] Update Song.file_path in database after moving to BPM folder
- [x] T057 [US3] Implement !bpm command in src/bot/commands.py to list songs in BPM range
- [x] T058 [US3] Implement !search command in src/bot/commands.py to search library by text
- [x] T059 [US3] Implement !status command in src/bot/commands.py showing queue and bot status
- [x] T060 [US3] Implement !help command in src/bot/commands.py with command reference

**Checkpoint**: Full P1-P3 workflow complete. Songs download, analyze, and organize.

---

## Phase 6: Deployment & Operations

**Purpose**: Make the bot run reliably on Raspberry Pi Zero 2 W

- [ ] T061 Create deploy/djbot.service systemd unit file per quickstart.md
- [ ] T062 Create deploy/setup.sh with Pi setup script (apt packages, venv, autofs config)
- [ ] T063 Add graceful shutdown handling in src/main.py (signal handlers, queue persistence)
- [ ] T064 Add startup recovery in src/queue/processor.py (resume incomplete jobs on restart)
- [ ] T065 Add NAS connectivity check in src/config.py with fallback to local queue
- [ ] T066 Add memory monitoring in src/main.py (log warning if >400MB used)

**Checkpoint**: Bot runs reliably on Pi, survives reboots and network issues

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Quality, documentation, and final validation

- [ ] T067 [P] Add docstrings to all public functions in src/
- [ ] T068 [P] Run ruff check and fix all linting issues
- [ ] T069 [P] Run pytest and ensure all tests pass
- [ ] T070 Validate quickstart.md by following steps on fresh Pi
- [ ] T071 Create example .env.example with required configuration
- [ ] T072 Update CLAUDE.md with any new patterns discovered during implementation

---

## Dependencies & Execution Order

### Phase Dependencies

```
Phase 1: Setup          → No dependencies
Phase 2: Foundational   → Depends on Phase 1, BLOCKS all user stories
Phase 3: US1 (P1)       → Depends on Phase 2
Phase 4: US2 (P2)       → Depends on Phase 2 (can parallel with US1 after foundation)
Phase 5: US3 (P3)       → Depends on Phase 2 (can parallel with US1/US2 after foundation)
Phase 6: Deployment     → Depends on Phase 3 (MVP)
Phase 7: Polish         → Depends on all prior phases
```

### User Story Dependencies

| Story | Depends On | Can Parallel With |
|-------|------------|-------------------|
| US1 (P1) | Phase 2 only | US2, US3 (after Phase 2) |
| US2 (P2) | Phase 2 only | US1, US3 (after Phase 2) |
| US3 (P3) | Phase 2 only | US1, US2 (after Phase 2) |

### Within Each User Story

1. Tests MUST be written and FAIL before implementation
2. Models/utilities before services
3. Services before commands
4. Core implementation before integration

### Parallel Opportunities

**Phase 1**: T003, T004, T005 can run in parallel

**Phase 2**: T008-T011 (models/db), T014-T017 (queue), T018-T021 (bot) can run in parallel

**Phase 3 (US1)**: T024-T028 (tests) can run in parallel

**Phase 4 (US2)**: T038-T040 (tests), T042-T044 (analyzers) can run in parallel

**Phase 5 (US3)**: T050-T051 (tests) can run in parallel

**Phase 7**: T067, T068, T069 can run in parallel

---

## Parallel Example: Phase 2 Foundation

```bash
# Launch model and DB tasks:
Task: T008 "Create src/models/__init__.py"
Task: T009 "Create src/models/song.py with dataclasses"
Task: T010 "Create src/db/__init__.py"
Task: T011 "Create src/db/repository.py"

# Launch queue tasks (parallel with above):
Task: T014 "Create src/queue/__init__.py"
Task: T015 "Create src/queue/processor.py"

# Launch bot tasks (parallel with above):
Task: T018 "Create src/bot/__init__.py"
Task: T019 "Create src/bot/client.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Message bot → song downloads
5. Deploy to Pi and test

### Incremental Delivery

1. **Setup + Foundation** → Project compiles, tests run
2. **Add US1** → Bot downloads songs (MVP!)
3. **Add US2** → Songs have BPM/key analysis
4. **Add US3** → Songs organized by BPM
5. **Deploy** → Running on Pi
6. **Polish** → Documentation, cleanup

### Suggested MVP Scope

**Minimum deliverable**: Phase 1 + Phase 2 + Phase 3 (US1)

This delivers:
- Discord bot accepts song requests
- YouTube download works
- Songs saved to NAS
- Duplicate detection via fingerprint

Analysis (US2) and organization (US3) can follow incrementally.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [US#] label maps task to specific user story
- TDD required: write failing tests before implementation
- Commit after each task or logical group
- P4/P5 (set suggestions, structure detection) intentionally excluded - deferred to future hardware
- Memory constraint: never load full audio file into RAM, use streaming

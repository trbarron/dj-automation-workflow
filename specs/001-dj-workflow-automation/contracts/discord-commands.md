# Discord Bot Commands Contract

**Date**: 2025-01-29
**Branch**: `001-dj-workflow-automation`

## Overview

The DJ bot uses Discord as its primary interface. Users interact via a dedicated channel using explicit commands. The bot responds with status updates and confirmations. All responses use text characters instead of emojis.

---

## Command Interface

### Download Command (Primary)

Songs are downloaded using the `!dl` command. Regular messages are ignored to prevent accidental downloads.

#### !dl / !download

Download a song from YouTube.

**Input**: `!dl <artist - song name>` or `!download <query>`
```
!dl Daft Punk - Around the World
!dl deadmau5 strobe
!download 128 bpm house track energy
```

**Response Flow**:
```
User: !dl deadmau5 strobe

Bot: Queued: "deadmau5 strobe"

Bot: Searching for "deadmau5 strobe"...

Bot: Downloading "Deadmau5 - Strobe"...

Bot: Analyzing audio...

Bot: [+] Added to library
     File: /mnt/music/125-130/Deadmau5 - Strobe.mp3
     BPM: 128 | Key: Am | Energy: 7/10
```

**Error Response**:
```
Bot: [NOT FOUND] Could not find "nonexistent song xyz"

Bot: [FAILED] Download failed
```

---

### Other Commands

#### !library / !list

Show recent songs in library.

**Input**: `!library` or `!library 10`

**Response**:
```
**Library** (showing last 5):

1. Deadmau5 - Strobe (128 BPM, Am)
2. Daft Punk - Around the World (121 BPM, Gm)
3. Justice - Genesis (123 BPM, Dm)
4. Kavinsky - Nightcall (97 BPM, Fm)
5. The Chemical Brothers - Block Rockin (110 BPM, Em)

Total: 47 songs | Use `!library 20` for more
```

#### !status

Show current queue and processing status.

**Input**: `!status`

**Response**:
```
**Bot Status**

[OK] Online | Memory: 245MB / 512MB
Storage: [OK] Online | 47 songs in library

**Queue:**
  1. [...] Processing: "Eric Prydz - Opus"
  2. [>] Queued: "Bicep - Glue"
```

#### !search <query>

Search library (not YouTube) for existing songs.

**Input**: `!search 128`

**Response**:
```
**Found 8 songs matching "128":**

1. Deadmau5 - Strobe (128 BPM)
2. Eric Prydz - Opus (128 BPM)
3. Disclosure - Latch (128 BPM)
...
```

#### !info <song_id or partial name>

Show detailed info for a song.

**Input**: `!info strobe`

**Response**:
```
**Deadmau5 - Strobe**

BPM: 128.2 (confidence: 0.94)
Key: A minor (confidence: 0.78)
Energy: 7/10
Duration: 10:34

File: `/mnt/music/125-130/Deadmau5 - Strobe.mp3`
URL: https://youtube.com/watch?v=...

Added: 2025-01-28
```

#### !bpm <range>

List songs in a BPM range.

**Input**: `!bpm 125-130`

**Response**:
```
**Songs in 125-130 BPM:**

1. Deadmau5 - Strobe (128, Am)
2. Eric Prydz - Opus (126, Cm)
3. Disclosure - Latch (128, Gm)
4. Maceo Plex - Conjure (127, Dm)

4 songs in this range
```

#### !cancel / !stop

Cancel the current download job.

**Input**: `!cancel` or `!stop`

**Response**:
```
Cancelled: "Eric Prydz - Opus"
```

**If no active download**:
```
No active download to cancel.
```

#### !help

Show available commands.

**Input**: `!help`

**Response**:
```
**DJ Bot Commands**

!dl <song>       - Download a song (e.g., !dl Daft Punk - Around the World)
!library [n]     - Show recent songs (default 5)
!status          - Bot and queue status
!search <query>  - Search your library
!info <song>     - Detailed song info
!bpm <range>     - Songs in BPM range (e.g., 125-130)
!cancel          - Cancel current download
!help            - This message
```

---

## Message Parsing Rules

1. **Explicit commands only**: Messages must start with `!` to trigger bot actions
2. **Download requires !dl**: Song downloads require the `!dl` or `!download` command
3. **Query extraction**: Everything after the command name is the query
4. **Multiple songs**: Process one at a time, queue others
5. **Non-command messages**: Ignored (prevents accidental downloads)

---

## Response Format Standards

### Status Indicators
| Text | Meaning |
|------|---------|
| `Searching for...` | Searching YouTube |
| `Downloading...` | Downloading audio |
| `Analyzing audio...` | Running BPM/key analysis |
| `[+] Added to library` | Success |
| `[NOT FOUND]` | Song not found |
| `[FAILED]` | Error (permanent) |
| `[EXISTS]` | Already in library |
| `[DUPLICATE]` | Audio fingerprint match |
| `[...]` | Processing |
| `[>]` | Queued |
| `[OK]` | Status OK |
| `[X]` | Status offline/error |

### Message Editing

The bot edits its own messages to show progress rather than sending multiple messages:

```python
msg = await ctx.send('Queued: "query"')
# ... search completes ...
await msg.edit(content='Searching for "query"...')
# ... download completes ...
await msg.edit(content="[+] Added to library\nBPM: 128 | Key: Am | Energy: 7/10")
```

This reduces notification spam and provides cleaner history.

---

## Rate Limiting

- Max 1 download per user in queue at a time
- Additional requests queued behind current one
- 5-second cooldown between commands per user

---

## Error Handling

| Error | User Message | Action |
|-------|--------------|--------|
| Song not found | `[NOT FOUND] Could not find "query"` | User tries different query |
| Download failed | `[FAILED] Download failed` | User can retry with !dl |
| Analysis failed | `[+] Downloaded (analysis failed)` | Save with null analysis |
| Already exists | `[EXISTS] Already in library: Title` | Skip download |
| Audio duplicate | `[DUPLICATE] Already have: Title` | Skip (fingerprint match) |

---

## Future Commands (P4/P5)

Reserved for future implementation:

- `!suggest <songs...>` - Get set order suggestion
- `!mix <song1> <song2>` - Get mix point suggestions
- `!structure <song>` - Show song structure analysis
- `!playlist <name>` - Create/manage playlists

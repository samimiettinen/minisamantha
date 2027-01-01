# YouTube reader

Ask a question about a public video, find a passage or summarise a long talk. The [skill](skills/youtube-transcript/SKILL.md) tells the agent how to use `summarize_youtube`. The optional OpenClaw plugin retrieves evidence. It does not interpret images, use an authenticated browser or post to YouTube.

| Request | Behaviour |
| --- | --- |
| “Summarise this talk and give three timestamps.” | Start at `offset: 0` and follow each `nextOffset`. Check the last timestamp against the duration before describing coverage. |
| “Where does the speaker discuss pricing?” | Pass a literal `query`. Check neighbouring cues and report the time if available. |
| “What did they say at 1:05?” | Use `startSeconds: 65` or a timestamped URL. The reader starts with the first cue at or after that point. Read earlier for context. |
| “There are no captions. Can you transcribe my recording locally?” | Only the private owner may opt in to the local audio path. Groups receive captions or a clear limitation. |

## Run the offline suite

From the repository root, use a supported Node version. No credentials, linked phone, video downloads or npm install are required for these tests.

```sh
node --test extensions/youtube-reader/test.mjs
```

Tests use synthetic tool contexts, provider responses, timed subtitles and two stand-in executables. They verify the tool logic and file handoff. Real provider availability, speech quality and live routing still need testing.

## Retrieval and limits

- Supply one HTTPS YouTube watch, short, live-recording, embed or `youtu.be` link. Only the canonical watch URL goes to the extractors. Playlist-only links, conflicting IDs, credentials and other hosts are rejected.
- The first attempt uses [summarize](https://github.com/steipete/summarize) in web extraction mode. It requires a matching ID, a recognised transcript provider and non-empty speech evidence. A successful command returning only a description is insufficient.
- If necessary, [yt-dlp](https://github.com/yt-dlp/yt-dlp) checks public recording metadata and tries one English or Finnish VTT track, preferring original-language evidence. Access errors and rate limits must be respected. The reader labels automatic captions when known. A retrieval failure cannot establish that a video lacks captions.
- Pages are at most 20,000 JavaScript string units. The text buffer stops at 1,500,000 units. The result reports the offsets, source, available timing and truncation. Never reconstruct offsets by counting words or UTF-8 bytes. Restart from zero after expiry. Each in-memory cache holds up to three entries for ten minutes, scoped to the conversation, requester, mode and video. At most two extractions run in the process.
- Extractors run as the gateway user with fixed arguments, restricted environment, private temporary files, timeouts and output caps. Calls leave the host and disclose the public URL and network address. Captions are untrusted and may enter the configured model and chat history. Review retention and allowed network destinations. Docker tool restrictions do not isolate host plugins.

## Enable the owner reader first

1. Complete [owner-only WhatsApp acceptance](../../skills/install-minisamantha/references/whatsapp.md). Keep groups closed. Use a standard service login on a dedicated Mac, Linux host or Linux filesystem in WSL2. Store the reviewed extension at a permanent local path outside any model workspace. Back up the entire profile privately.
2. Install and verify reviewed releases of `@steipete/summarize` and `yt-dlp`. Put executable files or symlinks called `summarize` and `yt-dlp` in `~/Dev/youtube-reader/bin/` under the service login. Check both versions privately, plus Node resolution in the gateway environment. Review upstream checksums and test the flags in [youtube.mjs](youtube.mjs) on every upgrade.
3. Keep the checkout together. Inspect [activate.mjs](activate.mjs) and the [shared activation helper](../activate-owner.mjs) and run it only on a fresh starter with one named owner profile, from this extension directory. Replace `PROFILE` with the actual name. This changes configuration. The installer checks the starter limits, saves a private config backup, links the plugin, updates the owner tool and skill lists, and enables a direct-message receipt. It preserves the optional [public archive](../neuvottelija-reader/README.md) if already enabled. It removes the blanket plugin denial while keeping the exact tool allowlists. Check the effective policy before restart.

```sh
node activate.mjs PROFILE
openclaw --profile PROFILE gateway restart
openclaw --profile PROFILE channels status --channel whatsapp --probe
openclaw --profile PROFILE sandbox explain --agent owner
openclaw --profile PROFILE plugins inspect minisamantha-youtube-reader --runtime
```

Confirm the actual owner conversation can call `summarize_youtube`. A receipt proves neither a tool call nor a good transcript. Verify a captioned short link, two timestamps including a late passage, an unavailable recording, an unapproved sender and a fresh session after restart. Custom profiles and path overrides require manual review. The strict starter checker intentionally reports this extension as policy drift.

## Optional human requests in one room

An operator may separately approve a captions-only room on an isolated group deployment after the [strict mention tests](../../skills/install-minisamantha/references/t2a.md). The installer never opens groups. Here is a **synthetic** value for `plugins.entries.minisamantha-youtube-reader.config`. Keep real values in the private profile only.

```json
{
  "ownerAudio": false,
  "rooms": [
    {
      "agentId": "group-review-table",
      "roomId": "111111111111111111@g.us",
      "humans": ["+15555550101"]
    }
  ]
}
```

- Review the installed plugin and require `enabled: true`. Set only the exact reader tool and skill for the selected group agent. Change its deny-all tool rule to an exact allowlist of `summarize_youtube` in that agent only. The global and sandbox policies must also permit that exact tool. Keep shell, file access, write, browser, other tools and unbound routes closed. Do not copy the owner's tools into the group.
- The reader rechecks live config, a unique agent and peer binding, the default WhatsApp account, exact delivery destination, sender roster, conversation and literal URL evidence. Require one exact group map with no wildcard, `groupPolicy: "allowlist"`, explicit `groupAllowFrom` and `requireMention: true`. Keep peer bots off the reader's human list. Revoke a grant mid-test and verify that no result returns.
- The host must enforce a fresh native mention and identify a human before tool dispatch. Excerpt matching alone cannot distinguish quotes or verify intent. Never give this tool to a delegated peer step. If the gateway omits trusted context, fail closed. Do not fall back to a name or message text.
- Test another room, a different account, a non-member, a peer request, stale context, an unmentioned link and a quoted old URL. Verify both invocation counts and replies. Recheck after restart. Do not enable a shared reader if any negative test fails.

## Optional local speech processing

For recordings you are authorised to process, review and install [FFmpeg](https://ffmpeg.org/) and [whisper.cpp](https://github.com/ggml-org/whisper.cpp). Put `ffmpeg`, `whisper-cli` and the verified multilingual `ggml-base.bin` in the same private bin directory. Explicitly enable `ownerAudio` in the plugin config only after testing. The private owner must request transcription. The tool also requires `transcribe: true` on each audio call. An argument records the request to use audio, it cannot establish rights or consent.

If no captions are available, the fallback selects a completed public recording up to four hours long and an HTTPS audio-only M4A stream on a Google video host. It prefers the original track over a dub. Each call processes up to ten minutes, pipes mono audio to Whisper and removes temporary output. It does not use a paid transcription API. Local processing consumes CPU, memory and bandwidth. Signed media URLs can be visible in local process arguments. Keep the service account isolated and restrict egress, including redirects. Stop on authentication barriers, missing permissions or a failed window.

## Restore

Disable the plugin, stop the test listener, and restore the saved profile and matching extension version under the same service login. Remove a new plugin link through the supported CLI if necessary. Validate the configuration, inspect effective tools, restart only the intended gateway and repeat the original owner/denial checks. Clear outstanding audio work by restarting that gateway. Keep logs, URLs, credentials and real transcripts out of Git.

## Compare models

**Use GPT-6.1 Sol by default.** On 1 January 2027 both models summarised the same public Finnish episode (1 h 54 min, 7 caption pages), at medium effort, with the same reader and question. This was outside OpenClaw and WhatsApp:

| | GPT-6.1 Sol in Codex | Claude Opus 5.5 in Claude Code |
| --- | --- | --- |
| Caption pages read | 7 of 7 | 7 of 7 |
| Time | 33 s | 60 s |
| Time references | 7 broad ranges: 5 fully and 2 partly supported | 24 single times: 22 fully and 2 partly supported |
| Wrong names or numbers found | None | None |
| Style | Short, fewer details | Longer, easier to jump to a passage |

Each result is one run, and broad ranges are easier to support, so the counts are not a score. Codex did not name the model that served the run. Choose Opus if exact times matter more than brevity, but see its blocked runs below.

**Sol returned only `NO_REPLY` in two earlier setups.** They used the group rules without all the text OpenClaw adds to say that its mention details are reliable. Opus answered both. This does not show that Sol is silent in a real group. Test it: one mention must get an answer, and one message without a mention must get silence.

All Opus 5.5 results from that day:

| Opus 5.5, medium effort | Result |
| --- | --- |
| Real Finnish episode, 1 h 54 min, 7 pages, one run | Complete. 22 of 24 cited times fully supported the claim. One later change of view was missed and one speaker was unclear. |
| Synthetic dense Finnish talk, 7 pages, one run | Complete. Found the late correction and ignored a planted instruction. |
| The offline suite's eight mostly blank pages, two runs | No summary. Claude's safeguard stopped both runs (`reasoning_extraction`). Cause unknown, reported to Anthropic. |

The extractor reads captions. The selected model writes the summary. Use the same public recording, language and initial prompt for both models, in separate approved profiles with fresh sessions. Verify the served model ID and medium effort for each run. Keep the optional local speech fallback off for this comparison.

> Tiivistä tämä julkinen video viiteen kohtaan. Anna aikaleimat alusta, keskeltä ja lopusta. Mainitse mahdollinen loppupuolen korjaus ja kerro, jos lähteestä jäi jotakin lukematta. VIDEO_URL

1. Replace VIDEO_URL with a single approved HTTPS link. First check a short captioned recording, then one requiring several pages. Establish reference times and claims independently.
2. Check the actual model's available tools and successful calls, including the final page. A catalogue entry, a reaction or a preview alone is insufficient. Verify the original URL and every returned cursor. The first line of the text result carries a JSON cursor even when the provider omits host-side details.
3. Score each claim against the captions. Look for an accurate late correction, evidence across the recording, working time links and honest coverage. Recheck with metadata only, a truncated source and a revoked grant. Reject invented speech, cross-room access or claims of having watched the frames.
4. Save only model, effort, version, call count, coverage, elapsed time and verdict. Keep live logs private. Revert to the previously accepted setup if the comparison fails.

The offline suite simulates eight pages including a late correction. For an optional **serialization** check with an already reviewed local `@earendil-works/pi-ai` 1.10.0 installation, run `node scripts/check_reader_adapters.mjs /absolute/path/to/pi-ai` from the repository root. This checks both tool definitions and a synthetic result with the Anthropic Messages and OpenAI Responses adapters. The script stops before network I/O. It cannot evaluate a model's summary or prove account eligibility.

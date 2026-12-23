# Finnish WhatsApp voice

A private WhatsApp voice note can get a short spoken Finnish answer. **Whisper recognises the question.** A separate local synthesiser reads the reply. The service runs multilingual OpenAI Whisper Medium with Finnish selected, CPU inference, up to six threads, 16 kHz mono, word timestamps, temperature zero, FP32 and no previous-text conditioning. There is no speech API key or per-minute speech service. CPU, storage and the answering model still have costs or limits.

The owner path runs once, without glossary hints. The optional [room extension](../../extensions/whisper-room/README.md) handles explicit clip requests in one mention-gated room. Neither path enables peer dispatch. YouTube keeps its own caption-first access and audio policy.

## Install on the separate host

Use a fresh [closed profile](../install-minisamantha/references/install.md) with its gateway stopped. Work as the standard service user in the reviewed repository root. Use Python 3.12 and FFmpeg with libopus. On macOS, install the Finnish **Satu** system voice and check `say -v '?'`. On Linux and Windows WSL2 install `espeak-ng` with Finnish support in Linux. Install FFmpeg for the gateway too. Check free disk and memory before downloading multi-gigabyte weights.

Use the reviewed Python environment and dependency sources. On Linux a compatible CPU-only PyTorch wheel avoids optional GPU packages. The first setup needs internet for dependencies and weights. If either destination exists, review that installation separately. These commands create a fresh copy and never install a tool in a room.

```sh
(
  set -eu
  umask 077
  root="$HOME/.openclaw-minisamantha"
  code=skills/whisper-medium-fi
  voice="$root/voice"
  owner="$root/workspaces/owner/skills/whisper-medium-fi"
  test -f "$root/openclaw.json"
  test -d "$root/workspaces/owner"
  test ! -e "$owner"
  python3.12 -B skills/install-minisamantha/scripts/check_whatsapp.py --stage closed
  mkdir "$voice"
  mkdir -p "$root/workspaces/owner/skills"
  mkdir "$owner"
  cp "$code/SKILL.md" "$owner/"
  cp "$code/scripts/voice.py" "$code/scripts/name_review.py" "$code/tts.json" "$voice/"
  chmod 600 "$voice/tts.json"
  python3.12 -m venv "$voice/.venv"
  "$voice/.venv/bin/python" -m pip install -r "$code/requirements.txt"
  "$voice/.venv/bin/python" -I -B "$voice/voice.py" prepare
  "$voice/.venv/bin/python" -I -B "$voice/voice.py" selftest
)
```

The self-test speaks a synthetic Finnish sentence, encodes it to Ogg/Opus and checks that Medium recognises “maanantai”. Stop on an empty voice, missing codec, bad checksum, timeout or wrong word. Downloaded weights are checked against the pinned Whisper package at every load. Only `prepare` downloads them. Runtime uses the verified local path.

## Preview and enable

Run from the repository root. The [monthly model check](../install-minisamantha/references/subscription.md) is separate. Complete it before the first online chat. Voice alone leaves the selected model unchanged.

```sh
python3.12 -B skills/install-minisamantha/scripts/configure.py --voice
```

After the owner approves, repeat with `--apply`. Both commands repeat the local speech test and validate a temporary candidate using the named OpenClaw profile. Keep the printed private backup filename. Check `openclaw --profile minisamantha config validate --json` and the [WhatsApp stages](../install-minisamantha/references/whatsapp.md) before starting a pilot. Keep the service environment free of TTS overrides. Review `/tts status` privately after linking. Check that the selected provider is `tts-local-cli`, the owner mode is `inbound`, and summarisation is off. Do not select another provider by slash command.

- The host media CLI accepts the first local audio attachment under this profile’s inbound storage. It rejects links, indirect paths and notes over 12 MiB or five minutes. It decodes one extra second to catch excess duration. A slow machine can hit the 300-second timeout. Ask for a shorter note.
- The owner agent retains read-only permissions. The host renders final replies through the bundled local CLI with text on stdin. The local persona has a single binding and fails closed. Very short answers, long or marked-up replies, and failed synthesis may stay as text. No automatic voice for text messages or groups.
- Whisper and speech synthesis run locally. The chat model can receive the transcript and conversation context. Review native media forwarding, logs, gateway retention, account settings and backups before sharing sensitive material. Verify on harmless audio first.
- Send “Mikä päivä tulee maanantain jälkeen?” from the approved human account. Expect a Finnish spoken answer mentioning Tuesday. Then send text and check for a text reply. Reject a stranger and an unmentioned room message. Test a missing weight and a failed renderer with the gateway isolated. Verify no remote speech route or second reply. Stop the pilot on any mismatch.

To undo, stop the gateway, restore the matching `before-options-*.json` copy to `openclaw.json` with mode 600, and repeat the closed checks. The copy predates later changes. Review those separately. Remove only the new skill and voice directory after confirming no remaining references. Cached weights can be shared by other applications.

## Review a local clip and Finnish spellings

Use only material you have permission to process. No recordings or glossary entries ship with this kit. With no glossary, the review returns the raw timestamped transcript. For a comparison, make a private copy of [glossary.example.json](glossary.example.json) outside Git and supply it with `--glossary`. A synthetic example follows.

```json
{
  "revision": 1,
  "terms": ["Kultalahti"],
  "rules": [
    {"from": "Kulta lahti", "to": "Kultalahti", "status": "review"}
  ]
}
```

```sh
voice="$HOME/.openclaw-minisamantha/voice"
"$voice/.venv/bin/python" -I -B "$voice/voice.py" review "$HOME/clip.ogg" \
  --language fi --start 0 --seconds 60 --glossary "$voice/private-glossary.json"
```

`raw` keeps the words and original timestamps. `guided` uses the first 35 terms in a separate pass and is null for an empty glossary. `name_review` applies only operator-approved rules to a separate copy of the raw segments. Review candidates, including near matches and domain-like suffixes, remain uncertain. Change `review` to `approved` only after listening and increment the private revision. Rules cannot chain. The tool never learns or publishes names. Protect the JSON output like the original.

Clip limits are 1–300 seconds from a start of 0–36,000 seconds. English or automatic language detection selects Turbo by default. Prepare it separately with `prepare --model turbo` if needed. You can explicitly select `--model medium` for multilingual review. There is no automatic model download or substitution.

See [Whisper](https://github.com/openai/whisper), [OpenClaw audio](https://docs.openclaw.ai/nodes/audio) and [local TTS configuration](https://docs.openclaw.ai/tools/tts/configuration).

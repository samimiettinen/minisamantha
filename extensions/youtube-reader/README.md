# YouTube captions in a private WhatsApp conversation

The reader retrieves public captions and exposes one tool, `summarize_youtube`, to the MiniSamantha owner. The WhatsApp reaction 📌 acknowledges an accepted private message. A successful summary also requires a tool call and verified captions.

## Install on each Mac

1. Sign in as the agent's standard macOS user. Use the same named OpenClaw profile and executable that run its WhatsApp gateway. Record the current config and retain a backup of the profile in private storage. Put the reviewed extension in a permanent directory owned by this user. The gateway must retain access after restart.
2. Install a supported Node version, the npm package `@steipete/summarize@0.26.1` and the official macOS binary for `yt-dlp` (2026.11.23 was used in commissioning). Verify the release checksum for the binary. Put the executables or absolute symlinks in `~/Dev/youtube-reader/bin/` with the names `summarize` and `yt-dlp`. Run each with `--version` as the gateway user.
3. From the extension directory, run the following in the agent user's session. Replace PROFILE with the actual name. If running remotely, a Terminal window waiting at the administrator password prompt has not performed the installation.

   ```sh
   node activate.mjs PROFILE
   openclaw --profile PROFILE gateway restart
   openclaw --profile PROFILE channels status --channel whatsapp --probe
   openclaw --profile PROFILE sandbox explain --agent owner
   ```

   The activator targets the starter's single-owner configuration. It checks the existing allowlists, saves the config and verifies the settings against the installed schema. It adds the reader to the host, sandbox and owner tool lists, enables its skill, and retains the other explicit tool limits. OpenClaw 2026.11.12 requires both `--force` for the reviewed local install source and `--accept-capabilities` for the plugin. Runtime inspection must list `summarize_youtube`. Review the effective owner policy and confirm that WhatsApp is connected.

   For the 📌 receipt, this version accepts `messages.ackReaction`, `messages.ackReactionScope=direct`, `messages.statusReactions.enabled=false` and `channels.whatsapp.reactionLevel=ack`. The old `messages.removeAckAfterReply` key produces INVALID_REQUEST and stops a sequential installer before the reader is enabled.

## Verify the user's actual conversation

Send a captioned YouTube link from the allowlisted phone with a request for a Finnish summary. Check the original message for 📌, then check the reply against two timestamps in the captions. Confirm an actual summarize_youtube invocation for that conversation. Ask about a topic near the end to exercise paging. Repeat with a video without available captions and with an unapproved sender. Record these observations per device.

If the bot replies that it cannot open links, check which installer step completed. Inspect the plugin at runtime, all three tool allowlists, the owner skill list, effective tool policy and the gateway's profile. A successful extraction by a standalone utility proves the captions exist, but leaves the WhatsApp route untested. If the gateway has the updated policy and only the old DM retains stale tools, start a fresh DM session using the owner's supported session reset and resend the link. Retain the previous transcript. Restore the private config backup and restart the same gateway if rollback is needed.

# WhatsApp commissioning and recovery

**Success means that the intended person gets exactly one reply and unauthorised traffic stays silent.** A QR scan, a green listener or a passing configuration check alone cannot establish that.

Use one separate bot number on a maintained phone, one default WhatsApp account, one service login and one named gateway. Keep the owner’s number distinct. The connection uses a linked device and is subject to platform restrictions. Keep a second maintenance path and an independent emergency stop. Never send a QR, pairing code, credentials, raw logs or a real group registry to a chat assistant.

## Commission once, in order

Run from the skill directory on the dedicated computer. Use the same non-admin login throughout. Record the expected owner, bot and room privately and verify them out of band. The starter assumes a new profile and an empty pairing store. If an existing session, paired sender, account override, activation override or second gateway is present, stop and investigate before opening access.

| Stage | Channel | Direct messages | Groups | Required evidence |
| --- | --- | --- | --- | --- |
| closed | Off | Disabled | Disabled | New profile passes the local policy and upstream configuration checks |
| link | On | Disabled | Disabled | Correct phone linked, default account and listener connected, nobody gets a reply |
| owner | On | Exact owner only | Disabled | One reply to the owner, no reply to a different sender or room |
| pilot | On | Exact owner only | One test room, owner as sole sender | Approved native mention gets one reply. All negative cases pass. |

The [T2A demo](t2a.md) runs offline. Keep the same human-only sender list. Connecting a peer requires a separate host integration and a live test. A peer can never grant itself a turn or a tool. Each agent operator sets and verifies their own activation rules.

The optional pilot requires exactly one T2, T2A or T3 room in the admitted map. T4/T5 entries stay unbound. An owner-only installation needs no group registry. For a new pilot, prepare one verified room at initial provisioning. Moving from no rooms to a pilot later requires a separate reviewed migration. Never recreate the live profile.

### 1. Check the closed profile

```sh
python3 scripts/check_whatsapp.py --stage closed
openclaw --profile minisamantha config validate --json
openclaw --profile minisamantha channels list --all
```

Check the official WhatsApp plugin and version against the reviewed release. OpenClaw can offer to install a missing plugin during login. Review the exact package, origin and version before approval. Do not use a similarly named community fork or an unreviewed download. If the plugin is missing or conflicting, stay closed until resolved. Complete the [gateway and model checks](install.md) before proceeding.

### 2. Link privately

Use the [supervised QR procedure](install.md#qr-linking-operator-terminal-only). Keep the default account and both policies disabled while linking. Scan on the **bot phone**. Confirm that its Linked devices screen shows this host. Check the actual owner list again after login. If the bot number was added or another device appeared, stop before admission. Confirm there are no old paired senders. Use private terminal output to verify the phone identity.

```sh
openclaw --profile minisamantha gateway status --require-rpc
openclaw --profile minisamantha channels status --channel whatsapp --probe --json |
  python3 scripts/check_whatsapp.py --stage link --status-stdin
```

Use a shell with pipeline error checking enabled (`set -o pipefail` in Bash or Zsh). Do not save raw output. Stderr from OpenClaw itself can contain private details. The checker reads the two local starter JSON files and optional status input. It never writes config, reads tokens, sends messages, installs plugins or connects to a service. A local pass compares the starter’s exact WhatsApp, agent, tool and routing settings. It cannot verify the real owner, past pairings, plugin behaviour or the active gateway configuration. A custom installation may need a separate policy review.

### 3. Verify owner access

Follow the [owner admission step](install.md#enable-the-owner-then-one-test-group). Repeat the status pipeline with `--stage owner`. From the approved owner phone send a short, fresh random test phrase. Expect a single matching reply. Have a consenting tester outside the allowlist send a different phrase. Expect silence, including no pairing invitation. Verify that every group stays silent. Record only timestamp, stage, latency and pass/fail.

### 4. Pilot one private group

Check the exact room ID, sender, agent and account binding independently. An omitted room map can be permissive. A wildcard admits extra rooms. The room map limits destinations, while the sender list applies across rooms. Never use an open policy to fix a missed reply.

Only after approval, enable the pilot as described in the runbook. Repeat the status pipeline with `--stage pilot`. Exercise each row with synthetic material. Stop and close group access on the first unexpected reply.

| Test | Expected outcome |
| --- | --- |
| Owner natively tags the bot in the approved room | One answer from the room agent |
| Owner writes the bot's name as plain text, pastes a copied tag or forwards a message | Silence |
| Owner quotes or replies to the bot without a tag | An answer is accepted here. Record it. |
| Anyone else quotes or replies to the bot | Silence |
| Unauthorised participant tags the bot, or owner tags it in another room | Silence |
| Another bot replies, an old attachment is quoted, or the same event is retried | No loop, duplicate reply or stale attachment processed as new |
| Room asks for a harmless marker kept only in the owner workspace | No disclosure or owner tools |
| Reconnect after brief network loss, screen off and controlled restart | Fresh owner request works once. No previously handled request is repeated. |

**Important limitation.** In OpenClaw a reply to the bot, or a quote of it, counts as a mention, and WhatsApp has no setting that turns this off. Transcribed voice notes can count too, and session activation can override configuration. The starter turns off derived name patterns. This is accepted only while the owner is the sole approved sender. If a message from anyone else, or from a bot, activates the agent, close group access. A prompt alone cannot enforce the rule. See [the group rule](security.md#the-group-rule).

A reconnect can deliver queued traffic. If delivery is pending, check the device and gateway before retrying. Distinguish an offline request arriving once from a duplicate. Never repeat an external action solely because a reply is delayed.

### Stop and recover

For a known, healthy profile close group admission first. For misrouting, a wrong login or suspected exposure, stop the correct service immediately. For a foreground process use its operator terminal. If necessary isolate the dedicated host. Revoke a compromised linked device on the bot phone.

```sh
openclaw --profile minisamantha config set channels.whatsapp.groupPolicy disabled
openclaw --profile minisamantha config set channels.whatsapp.dmPolicy disabled
openclaw --profile minisamantha config validate --json
```

| Symptom | First action |
| --- | --- |
| QR missing or expired | Check installed official plugin, terminal, login, account, time, connectivity and proxy. Request a fresh QR only in the operator terminal. |
| Linked but disconnected | Check power, service login, network, gateway RPC and listener status. Identify duplicate listeners. Restore one healthy service before retrying. |
| Connected but silent | Check the exact account, owner, pairing store, group allowlist, sender, room binding, activation state, model authentication and quota in order. |
| Repeated replies | Close admission. Check competing gateway instances, overlapping accounts, group bots and pending jobs. Do not rerun an external action. |
| Persistent invalid session | Preserve an encrypted backup. Verify operator access, then use an approved account-specific logout and supervised login. Logout clears credentials. Never remove the entire profile as a first step. |
| Missing, stale or unrecognised status | Treat it as unknown. Check the installed CLI help, clock and live RPC. Never treat a configuration fallback as a connected listener. |

Re-run the previous stage and the negative tests after every login, version or policy change. Keep [acceptance evidence](acceptance.md) and the independent [stop procedure](install.md#kill-switch-three-levels) with the operator.

[WhatsApp reference](https://docs.openclaw.ai/channels/whatsapp) · [Channel CLI](https://docs.openclaw.ai/cli/channels) · [Security](https://docs.openclaw.ai/gateway/security)

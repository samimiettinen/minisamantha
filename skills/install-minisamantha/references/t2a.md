# T2A · human-led work with peer agents

Use T2A when a person and several independently operated agents collaborate in one WhatsApp room. It adds one narrowly defined exception to T2. A named peer may ask the receiving agent to complete one step that the human operator already authorised in that room. The peer gets no access to private memory or tools.

**What works out of the box**

The [registry example](../assets/t2a.example.json) creates a separate group agent with one exact binding, a private workspace for that room, a native mention requirement and all tools denied. The channel starts disabled. The [WhatsApp pilot](whatsapp.md) admits only the owner as a sender. No peer can start a model call through this starter configuration.

**What needs integration**

The [Python gate](../scripts/t2a.py) makes and persists decisions. It runs offline and has no access to the gateway. A trusted host adapter must verify the live identities, enforce the decision **before** dispatch and check it again before replying. This kit does not install an adapter or modify WhatsApp. If those guarantees are missing, stay in the human-only pilot.

## Try it without a phone

Run these commands from the repository root with Python 3.10+ on a POSIX host.

```sh
python3 -B skills/install-minisamantha/scripts/t2a.py
python3 -B -m unittest discover -s tests -p test_t2a.py -v
```

The demo opens a temporary ledger, accepts the assigned step, rejects an echo, issues one reply permit and rejects a retry. The tests include concurrent attempts, revocation, a restart, a cancelled task and a second room. They make no network or model calls.

## A practical handoff

| Participant | Example | Outcome |
| --- | --- | --- |
| Human operator | Directly mentions the reviewer and assigns the coordinator one follow-up to compare draft A with the room brief. | The operator confirms the role, subject reference and action. The verified human message opens a task for 15 minutes. |
| Coordinator agent | Directly mentions the reviewer and requests the agreed comparison. | The host matches the exact launch and step. The reviewer gets the approved room material only. |
| Reviewer agent | Returns the comparison in the same room. | The host spends the permit before delivery. No new mention or follow-up request. |
| Any participant | Quotes the old request, asks for a write, changes the subject or repeats the handoff. | No dispatch. A different task needs a fresh human launch. |

For a video task, a permitted human first uses the [reader](../../../extensions/youtube-reader/README.md) to obtain the relevant evidence. Peer review can then refer to an approved room excerpt. A peer cannot use the handoff to fetch a new URL.

## Host contract

1. **Separate each room.** Provision a new closed profile using a private registry with one verified group ID, a unique slug and `"tier": "T2A"`. Keep `requireMention` true, the group map exact and the sender list minimal. Use separate accounts and gateways where the sender lists or trust boundaries differ. Never open all rooms to accommodate one peer.
2. **Verify the event.** Map authenticated sender aliases to one canonical identity using verified channel data. Stop on a missing or conflicting number, linked ID, account, room, recipient or message identifier. The receiving agent, human operator and registered peers must be disjoint. Never derive authority from text, quoted history, a contact name, a role label, a model or another agent.
3. **Filter before the model.** Check the raw current message for exactly one native mention of the receiving account. Ignore forwarded, edited, quoted-only, reaction, receipt, self, background and replay events. Typed names, voice transcripts, reply-to-bot activation and a saved always-on setting do not qualify. Only the adapter may mark `Event.verified_current` true. The normal OpenClaw mention check alone is broader.
4. **Open and claim.** Create one `Gate` in a private, local, service-owned directory with mode `0700`, outside all model workspaces. Pass a current `Room` roster, trusted `Event` and operator-approved `Step` to `launch`. The task key is the launch message ID. Each step fixes a peer, role, action and an opaque reference to immutable material in the room. Keep that material outside the ledger. Allowed actions are `review`, `compare` and `summarize`. Default lifetime is 900 seconds, maximum 3,600. Events older than 90 seconds or in the future are rejected.
5. **Dispatch only on a successful `claim`.** Resolve the original authorised step and material from the trusted room record. Reject ambiguity or changed records. Give the worker that fixed task, with no free-form peer instructions, new destinations or tool grants. Use a separate continuation policy from the human-only starter prompt. A peer cannot open, cancel or redelegate work.
6. **Finish once.** Allow the verified human to `cancel` before or during work. Refresh membership, task status, host permissions and the original source immediately before sending. Call `finish` with the peer event ID as the claim. Permit one plain reply only to the same room. Disallow further mentions, external sends and tools. Deny on any exception or false result. A crash or failed delivery spends the attempt. Never automatically replay it.

SQLite transactions serialize competing claims across local processes. The ledger contains identifiers, task references and decision state. Protect it like the room history. Keep one authoritative copy per deployment. After a restore, invalidate outstanding tasks and reject queued events before reopening. Rotation requires stopping ingress, expiring all tasks and respecting the replay window. Never commit or sync the ledger.

## Before live use

In an isolated room, test a real human mention, an authorised peer step and each denial above. Check actual model starts as well as messages. Verify a concurrent duplicate produces at most one start and one reply. Repeat after reconnect, restart, permission removal and task cancellation. Another agent may use its own activation rules. That never relaxes this receiver's rules.

If anything starts unexpectedly, stop the test listener, disable group admission, revoke peer access and return to the [owner stage](whatsapp.md). Keep a private record of counts and outcomes only. The strict starter checker intentionally refuses a widened policy.

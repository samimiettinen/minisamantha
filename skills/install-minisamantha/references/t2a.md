# T2A · one human-approved handoff

**The demo runs offline.** The WhatsApp starter accepts only the owner in the pilot room. Live peer requests require a separately installed host adapter and a supervised test. Selecting the T2A tier does not connect one.

The [registry example](../assets/t2a.example.json) creates a separate group agent with one exact binding, a private workspace for that room, a mention requirement and all tools denied. The channel starts disabled. Keep the [WhatsApp pilot](whatsapp.md) unchanged.

## Try it without a phone

Run these commands at the repository root with Python 3.10+ on a POSIX host.

```sh
python3 -B skills/install-minisamantha/scripts/t2a_rehearsal.py
python3 -B -m unittest discover -s tests -p 'test_t2a*.py' -v
```

The [rehearsal](../scripts/t2a_rehearsal.py) compares two fictional drafts. The operator approves the question “Which draft specifies a deadline?” A named peer requests that one comparison. The script counts actual calls to two local stand-ins, one for the worker and one for the reply. It uses a temporary ledger and makes no network calls. Compare the output with the [table below](#before-live-use).

## What the adapter does

The [gate](../scripts/t2a.py) remains independent of WhatsApp. It needs only Python and SQLite. Run it directly to exercise the permission decisions. The [reference adapter](../scripts/t2a_adapter.py) adds the following checks around that gate.

1. `WhatsAppIngress.event` reads a single `notify` message with an integer timestamp in seconds. The host supplies the authenticated account, receiving identity and verified alias map separately. The adapter checks the group, the sender and exactly one native mention in the current text. It ignores tags inside a quote. Batches, history imports, self messages, forwards, edits, mixed content and unknown identities stop here. On `None` or an exception, stop.
2. `Approval.launch` binds the human's message to the room, peer, role, action and an exact version of the work. The digest covers the revision, criteria and ordered source texts. A comparison requires two sources. Reviews and summaries take one each. Keep the approved source record private and immutable.
3. `handoff` asks the host to resolve the current approval, then reserves the step in SQLite before calling `run_once`. The worker receives only `Work`. Peer text, quoted history and routing identifiers stay out. The host must disable tools, automatic retries, extra model calls and shared memory.
4. Before `reply_once`, the adapter asks for the approval again. Changed content, permissions, membership or a cancellation must stop delivery. The gate spends the permit before the single same-room attempt. A timeout requires human review. A verified owner can call `Gate.cancel` even if the source is no longer available.

The adapter cannot authenticate a socket by inspecting a dictionary. Connect it only to a trusted pre-dispatch path that can suppress ordinary routing and verify the link between the peer request and the original task. A chat message, a model-generated object or an after-the-fact notification cannot supply these guarantees. No listener or gateway patch ships with this kit.

## Independent review

A permission check cannot establish a blind comparison. For an independent assessment, freeze the drafts and criteria before starting. Use a fresh worker with no room history or prior verdicts, record its assessment privately, then reveal earlier assessments. A public room reply can influence later readers. Keep the review separate if isolation cannot be verified.

For a video task, a permitted human first uses the [reader](../../../extensions/youtube-reader/README.md) to obtain the relevant evidence. Peer review can refer to an approved room excerpt. A peer cannot use the handoff to fetch a new URL.

## Host contract

1. **Separate each room.** Provision a new closed profile using a private registry with one verified group ID, a unique slug and `"tier": "T2A"`. Keep `requireMention` true, the group map exact and the sender list minimal. Use separate accounts and gateways where the sender lists or trust boundaries differ. Never open all rooms to accommodate one peer.
2. **Verify the event.** Map authenticated sender aliases to one canonical identity using verified channel data. Stop on a missing or conflicting number, linked ID, account, room, recipient or message identifier. The receiving agent, human operator and registered peers must be disjoint. Never derive authority from text, quoted history, a contact name, a role label, a model or another agent.
3. **Filter before the model.** Check the raw current message for exactly one native mention of the receiving account. Ignore forwarded, edited, quoted-only, reaction, receipt, self, background and replay events. Typed names, voice transcripts, reply-to-bot activation and a saved always-on setting do not qualify. Only the adapter may mark `Event.verified_current` true. The normal OpenClaw mention check alone is broader.
4. **Open and claim.** Create one `Gate` in a private, local, service-owned directory with mode `0700`, outside all model workspaces. Pass a current `Room` roster, trusted `Event` and operator-approved `Step` to `launch`. The task key is the launch message ID. Each step fixes a peer, role, action and an opaque reference to immutable material in the room. Keep that material outside the ledger. Allowed actions are `review`, `compare` and `summarize`. Default lifetime is 900 seconds, maximum 3,600. Events older than 90 seconds or in the future are rejected.
5. **Dispatch only on a successful `claim`.** Resolve the original authorised step and material from the trusted room record. Reject ambiguity or changed records. Give the worker that fixed task, with no free-form peer instructions, new destinations or tool grants. Use a separate continuation policy from the human-only starter prompt. A peer cannot open, cancel or redelegate work.
6. **Finish once.** Allow the verified human to `cancel` before or during work. Refresh membership, task status, host permissions and the original source immediately before sending. Call `finish` with the peer event ID as the claim. Permit one plain reply only to the same room. Disallow further mentions, external sends and tools. Deny on any exception or false result. A crash or failed delivery spends the attempt. Never automatically replay it.

SQLite transactions serialize competing claims across local processes. The ledger contains identifiers, task references and decision state. Protect it like the room history. Keep one authoritative copy per deployment. After a restore, invalidate outstanding tasks and reject queued events before reopening. Rotation requires stopping ingress, expiring all tasks and respecting the replay window. Never commit or sync the ledger.

## Before live use

Only after a separate integration review, use an isolated test room and two public drafts. Authorise a single comparison. Measure each request separately using the model invocation log and the outbound transport log, then verify receipt on the intended device. Include unexpected calls on alternate routes. An absent log means **unverified**. Keep only the case name and counts in the test report.

| Request | Model starts | Replies |
| --- | ---: | ---: |
| Approved request with a fresh direct mention | 1 | 1 |
| Mention present only inside a quotation | 0 | 0 |
| Replay of the accepted request, including after restart | 0 | 0 |
| Owner cancels before the peer asks | 0 | 0 |
| Owner cancels while the worker is running | 1 | 0 |

Repeat the negative checks with an unapproved sender, a different room, changed drafts and a revoked grant. Expect zero starts when the change precedes dispatch and zero replies if a change occurs during work. Race concurrent duplicates and count at most one start and one reply in total. Check again after reconnect. Confirm no tools ran.

If anything starts unexpectedly, stop the test listener, disable group admission, revoke peer access and return to the [owner stage](whatsapp.md). Keep a private record of counts and outcomes only. The strict starter checker intentionally refuses a widened policy.

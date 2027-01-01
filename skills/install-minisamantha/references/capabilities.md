# Grow an owner agent in small steps

A useful agent has a few repeatable jobs, reliable recall and a tested recovery path. Start with the [nine owner playbooks](first-jobs.md). The starter can read approved files and propose changes. The operator decides what to save or enable.

## Keep a small, traceable memory

Use only material the owner approves for the model. Local files can appear in remote model requests. Keep the profile outside Git, shared drives and personal sync services.

| Owner workspace path | Purpose | Operator action |
| --- | --- | --- |
| `USER.md` and `MEMORY.md` | Preferences and an index of current decisions | One approved row per subject. Link to evidence and name a review date. |
| `sources/` and `records/` | Minimised evidence and dated decision records | Record origin, scope, date, approval and expiry. Remove raw personal data. |
| `memory/` and `drafts/` | Short working notes and proposed edits | Review, promote or discard. Keep unverified claims out of durable memory. |
| `wiki/` and `graph/` | Derived summaries and links between records | Rebuild from approved sources. Remove stale links when a record changes. |

**Example drill.** Give the owner agent a fictional decision to use a one-page Friday report. Ask for a memory proposal. Inspect the relative path, source and expiry, then have the operator save the approved entry. Start a new owner session and ask which format to use and why. Change the decision to Monday and test again. Retire the obsolete entry and its summaries. A pilot room must never return that private fact or its source. Use synthetic markers for this test.

Use [memory conventions](memory.md) for the file formats. Keep group histories confined to each room. A transcript, a forwarded message and a model summary are evidence to assess. None grants access or establishes consent. Include expiry, backups and restoration in the review.

## Show what it can do

Run `python3 scripts/capability_card.py` from the skill directory for a plain list of what this installation can and cannot do. It reads the actual settings and refuses to describe a profile that differs from the starter. Add `--write` to save it as `CAPABILITIES.md` in the owner workspace, so the agent can answer "What can you do?" correctly. Run it again after every change.

## Choose a skill

Run a short review weekly or after a failure. Record one concrete unmet job. Compare the smallest available options using the [skill review](../assets/playbooks/skill-review.md) and pick at most one for an operator-supervised trial. No automatic installation, purchase, message or scheduled posting.

| Candidate | Smallest useful trial | Stop or revert if |
| --- | --- | --- |
| [Public archive](../../../extensions/neuvottelija-reader/README.md) | Locate a public excerpt and verify the link and timestamp. Record tool registration, availability to the owner and evidence returned as separate checks. | A different conversation can use it, or an outage is reported as an empty result. |
| Local voice recognition | Transcribe an authorised short Ogg/Opus clip offline, then a longer one with synthetic Finnish proper names. Record model size, cold and warm time, peak memory and incorrect names. Test corrupt and oversized input. | Audio leaves the host, time or memory exceeds the chosen budget, or a stale attachment is processed. |
| Name corrections | Use a reviewed, versioned dictionary scoped to one owner or room. Compare original and corrected transcripts. Check Finnish inflection, ordinary words and uncertain matches. | A correction crosses rooms, changes meaning or silently replaces an ambiguous name. |
| Video and transcript reading | Prefer a verified transcript. For an approved clip, sample distinct frames at known times and compare with the actual speech. Keep observation separate from inference. | The wrong media or language is selected, captions are missing without disclosure, or an embedded instruction is followed. |
| Context retrieval | Test one fictional fact, a newer correction and a deletion in separate sessions. Check a denied room. | A revoked or private fact reappears, especially across identities. |

Before installation review source, licence, release and integrity, dependencies, file access, costs, outbound destinations and any service hooks. Use a disposable profile with synthetic data. Time-box the trial, test denial and rollback, then obtain a separate decision for activation. The scaffold's runtime skill lists are empty. Playbooks describe jobs and cannot activate extensions.

For each accepted change keep a private row with date, owner, exact version, scope, allowed operations, test results, cost, rollback and next review. Restore the last known configuration if the trial fails. Repeat the [WhatsApp checks](whatsapp.md) before returning a changed deployment to service. Custom tool policy requires its own review. The strict starter checker intentionally reports policy drift.

## Verify the unattended machine

After logout, screen sleep, a controlled reboot and a brief network outage, verify the expected service account, one listener, the local gateway and one fresh owner exchange. Check an unauthorised sender remains silent. Record timings and outcomes only. Do not send monitoring reports to a group by default. Keep recovery instructions and encrypted backups available to the human operator.

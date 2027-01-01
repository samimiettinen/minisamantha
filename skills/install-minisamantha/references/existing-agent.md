# Review an agent that is already in use

Use this before you take over, update or copy from a running OpenClaw agent. The review reads settings and status. It changes nothing, restarts nothing, sends nothing and opens no conversation, memory or log.

On 1 January 2027 the maintainers reviewed one managed agent in daily use this way, against the [go-live page](go-live.md) and the [acceptance tests](acceptance.md). It was not installed with this kit. Its exact results stay with its operator.

## Three kinds of evidence

| Kind | Shows | Does not show |
| --- | --- | --- |
| **Seen in real use** | A setting, connection or job works on that computer, with its versions and local changes | That a new MiniSamantha installation works |
| **Written record** | What an operator reported on a date | That it is still true |
| **Fresh installation** | That these instructions work from an empty computer | That the agent keeps working for months |

One kind never fills in for another. In the review, real use showed a linked and connected WhatsApp, a gateway reachable only from its own computer, mentions required in every open room of the account in use, and a scheduled job that ran. It did not show that an unapproved person gets silence, that the agent returns after a restart, or that a backup opens. **For a fresh MiniSamantha installation, all of these remain untested.**

## Read-only order

Get the owner's agreement first. Ask for counts, versions, ages and yes or no. Do not print names, numbers, room or job names, paths or credentials. OpenClaw may add diagnostic lines to its own log when asked for status.

| Check | Look for |
| --- | --- |
| 1. Versions | The command line, the running gateway and the written plan agree. Read the Node.js path from the process that holds the gateway port, not from a terminal. |
| 2. Gateway | It answers, requires a token and listens only on the computer itself. |
| 3. WhatsApp | The expected account is linked, running and connected. Look for forgotten extra accounts: a stopped account with loose rules becomes a risk when someone starts it. |
| 4. Who gets in | Approved people, open rooms, mentions required, no route without a named chat, and no agent shared by a private chat and a room. |
| 5. Model | The selected model for every agent, no unexpected fallback, and a written reasoning level. An "expired" sign-in can be a short-lived token that renews itself. A failed renewal is a fault. Only a fresh answer proves the model works. |
| 6. Isolation | The sandbox setting of every agent. OpenClaw's sandbox is [off by default](https://docs.openclaw.ai/gateway/sandboxing), so "not set" means off. A short tool list limits what an agent can ask for, but those tools still run on the computer. |
| 7. Scheduled jobs | Active, last result and last run. "Loaded" does not mean "ran", and "ran" does not mean "received". |
| 8. Remote access | Firewall, keys instead of passwords, screen sharing, and whether the owner can remove the operator. |
| 9. Restart | When the computer and the gateway last started. A gateway that started hours later proves nothing about recovery. With disk encryption and no automatic login, name the person who signs in. |
| 10. Backup | Age, a copy away from the computer, and the date of the last test restore. |

Mark anything you could not see as **unknown**. Settings show what should happen, not what does.

## Tests that need more than reading

| Test | Where |
| --- | --- |
| Installation from the public instructions on an empty computer, including the sandbox image | Isolated computer |
| Unapproved person, unknown room, quote without a mention, and a harmless test phrase across chats | Isolated computer with a test number |
| Missing sandbox, missing credential file and lost model sign-in | Isolated computer |
| Opening a backup and starting from it with channels closed | Isolated computer |
| Update, failed update and return to the previous version | Isolated computer first, then a maintenance window |
| Turning on a sandbox or firewall on the agent in use | Isolated computer first, then a maintenance window with someone at the keyboard |
| [Restart drill](always-on.md#3-restart-drill), full shutdown and power cut | Maintenance window with the owner |
| Stop from outside the home network and [handback](managed-agent.md#handback-test) | Maintenance window with the owner |
| One answer to a fresh private message, and receipt of a scheduled message | The owner, at any time |

## What to copy into a new installation

Copy the method, not the files. Never move settings, credentials, rooms, memory or approvals from one person's agent to another's.

- **Status without control.** An owner or helper can get a login key that runs only fixed status commands and cannot open a shell.
- **Plan, then confirm.** Show the exact change, bind the approval to it, and stop if anything changes in between.
- **Update when idle.** Check for running work, keep the previous program folder and settings, and return to them if the check after the restart fails.
- **Local changes to an add-on.** Record a fingerprint. An update can silently replace the changed file.
- **Moving the computer.** The owner repeats a full shutdown and start without the operator's login before the operator leaves.

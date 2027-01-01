# Run an agent for someone else

Taking over an agent that is already in use? Start with the [read-only review](existing-agent.md).

Use this when one person looks after the computer (the **operator**) and another person uses the agent (the **owner**). The example below is fictional: Alex operates, and Robin, who runs a small design studio, is the owner.

## The rule

**The owner decides what the agent does. The operator keeps it running and does not read the messages.** Be honest about the limit: a person with administrator access to a computer can technically read what is on it. The agreement, separate logins and a short access list reduce this risk. They do not remove it.

## Who has what

| Thing | Owner | Operator |
| --- | --- | --- |
| Computer, WhatsApp number, SIM and phone | Owns them | No copy |
| Model subscription and its password | Owns it and signs in personally | Never sees the password |
| Disk recovery key and administrator password | Keeps them | Uses a separate administrator login |
| The agent's own login | Keeps the password | Uses it only during agreed maintenance |
| Remote access | Can switch it off without help | Own account and device, no shared login |
| Backups | Holds the encryption key | Checks that a backup exists and its age |
| Emergency stop | Can use it alone | Can use it too |

The operator never uses the owner's WhatsApp, email or model account. They are not an approved sender in the agent's WhatsApp, so their messages get no answer.

## Agreement to fill in

```text
Owner:                          Operator:
What the agent is for:
What must never be put into it:
Operator may do without asking:  [restart, read the health report]
Operator must ask first:         [updates, new jobs, any settings, any login as the agent]
Operator may see message content: no / only together with the owner, for this fault: ____
Response time and contact when it is down:
Who pays for the plan, number, computer and work:
Personal data: whose data, legal basis, who is responsible, written processing terms needed?
Ends when:                       Handback tested on:
```

If the agent handles other people's data, settle the data-protection roles before the first message. See the [deployment review](deployment-review.md).

## Update the job descriptions

The job descriptions are the files in `playbooks/`. The operator prepares a change in Git, and the owner approves the exact text.

1. The operator commits the change and sends the owner a short note: what changes and why.
2. The operator gets the release onto the computer, for example with `git fetch`, and previews one exact commit:

   ```sh
   python3 scripts/playbook_release.py preview --repo /path/to/clone --commit FULL_COMMIT
   ```

3. The owner reads every changed line and gives the approval code shown at the end.
4. The operator installs exactly that change:

   ```sh
   python3 scripts/playbook_release.py apply --repo /path/to/clone --commit FULL_COMMIT --approve CODE
   ```

5. Run one job with harmless material. To undo the release, run `python3 scripts/playbook_release.py rollback`.

The code stops working if the release or the installed files change after the preview. It shows that the approved text is the installed text. It cannot show who typed it, so keep the owner's message that contains the code. The tool changes only job descriptions. Settings, tools, memory and other skills need the [normal review](security-maintenance.md).

Keep one line per release: date, commit, what changed, the owner's approval, test result.

Never use one customer's text, examples or names in another customer's jobs or in a public repository.

## Health report

```sh
python3 scripts/health_report.py --backup-dir /path/to/backups
```

It shows whether the settings still match the starter, the running gateway and the command line are the same version, WhatsApp is connected, the last scheduled jobs worked, and how old the newest backup is. It prints no names, numbers, messages or job names, so the owner can send it to the operator. It sends nothing by itself. `FAIL` means someone should look. It does not replace a fresh test message from the owner's phone.

## Faults

Start from the health report, not from the logs. OpenClaw logs and transcripts can contain messages. If content is needed to find a fault, look at it together with the owner, write down what was opened, and keep no copy.

## Handback test

Do this before daily use, and again when the agreement ends. The owner does each step without the operator's help.

| Step | Pass |
| --- | --- |
| Switch off the operator's remote access | The operator can no longer connect; the agent still answers |
| Stop the agent and start it again | It answers after the start |
| Unlock the computer after a restart | It answers after the [restart drill](always-on.md#3-restart-drill) |
| Open the newest backup with the owner's key in a separate test folder | Settings and memory files are readable |
| Remove the linked device on the bot phone | The agent goes silent |

At the end of the agreement, also remove the operator's login, change the passwords the operator has known, reset the calendar address, sign the model account out of old devices and agree in writing that the operator has deleted all copies.

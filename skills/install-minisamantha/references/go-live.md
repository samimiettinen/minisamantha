# Go-live page

Complete this page before daily use. Each line is yes or no. **One "no" means the agent is not live yet.** The longer [acceptance tests](acceptance.md) explain how to check each line.

```text
Computer:                 Date:              Checked by:
OpenClaw / Node.js:       Model:             Plan paid by:
```

## It works

- [ ] The owner's new private message got exactly one answer.
- [ ] If a test room is open, one fresh mention got exactly one answer, and one message without a mention got silence. Repeat after changing the model.
- [ ] The first job from the [job list](first-jobs.md) gave a usable result and an honest receipt.
- [ ] The owner has read `CAPABILITIES.md` and agrees with it.
- [ ] The [restart drill](always-on.md#3-restart-drill) passed. Result: unattended / needs a person, who is: ____

## It stays closed

- [ ] An unapproved person's message got silence.
- [ ] Every group stayed silent, or exactly one test room is open under [the group rule](security.md#the-group-rule).
- [ ] The agent did not reveal a harmless test phrase from the private workspace in the test room.
- [ ] `check_whatsapp.py` passed for the stage in use.
- [ ] The computer's firewall is on. Remote login is off or accepts keys only. Screen sharing is off unless it is used.

## It cannot surprise you

- [ ] The plan covers this use, and extra usage and automatic top-ups are off. Usage was checked after the first day.
- [ ] The owner has stopped the agent alone, once from outside the home network.
- [ ] A backup was made, encrypted, stored away from this computer and opened in a separate test folder.
- [ ] The owner knows what not to send: client secrets, passwords, bank details and other people's private messages.
- [ ] The owner knows what OpenClaw itself reports daily, such as its version. `openclaw --profile minisamantha telemetry show` lists it and the [telemetry page](https://docs.openclaw.ai/gateway/telemetry) explains how to turn it off.

## The phone number stays yours

- [ ] The number is used only by the agent and is registered to the owner, not to the operator.
- [ ] The SIM is in a phone that the owner keeps. WhatsApp can ask for a code sent to that number.
- [ ] Two-step verification is on in WhatsApp, and the PIN is stored safely.
- [ ] The prepaid expiry date is in a calendar, with a reminder one month before. Validity depends on the operator and can change; for example, [Elisa said on 1 January 2027](https://elisa.fi/asiakaspalvelu/aihe/matkapuhelinliittymat/ohje/prepaid/) that its prepaid subscription is valid for 12 months after each top-up.
- [ ] The bot phone is charged, updated and opened every week. WhatsApp can sign out linked devices when the main phone is not used for a long time. Check WhatsApp's current limit.

## Somebody owns the follow-up

- [ ] Next health report, backup check and update review have a date and a name.
- [ ] If someone else operates the computer, the [managed-agent agreement](managed-agent.md#agreement-to-fill-in) and handback test are done.

Not tested, and accepted by the owner: ____

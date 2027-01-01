# Keep the agent running after a restart

Do this only after the [live WhatsApp tests](whatsapp.md) pass in the foreground. Use the agent's own standard login, except where a step says administrator. Stop the foreground gateway first, because only one gateway may use the profile.

## 1. Install the service

Run these on every platform. In WSL2, run them inside Linux.

```sh
openclaw --profile minisamantha gateway install --runtime node --runtime-path "$(node -p process.execPath)"
openclaw --profile minisamantha gateway status --deep --require-rpc
```

Check that the status shows this profile, this login, port 19789 and the Node.js version you reviewed. The service keeps the exact Node.js path. After changing the Node.js version, repeat the install command with `--force` and test again. If a service for another profile appears, stop and do not replace it.

## 2. Make it start after a restart

### macOS

OpenClaw installs a LaunchAgent, which **starts when the agent's login signs in**. It does not start at the login window. With FileVault on, someone also has to unlock the disk after a power cut. Keep FileVault on and plan for a person to do this.

1. As an administrator, make the Mac start when power returns and stay awake on mains power:

   ```sh
   sudo pmset -a autorestart 1
   sudo pmset -c sleep 0
   pmset -g custom
   ```

2. Set the container runtime to start when the agent's login signs in.
3. After any restart, sign in as the agent's login, wait for the container runtime, then lock the screen. Do not sign out, because signing out stops the agent.

Write down who can reach the keyboard, and how long the agent may be offline if nobody can.

### Linux

OpenClaw installs a systemd user service. An administrator has to allow it to run without a login:

```sh
sudo loginctl enable-linger AGENT_LOGIN
```

Then, as the agent's login:

```sh
loginctl show-user "$USER" -p Linger
systemctl --user is-enabled openclaw-gateway-minisamantha.service
```

Expect `Linger=yes` and `enabled`. A rootless container runtime also has to be enabled as a user service. An encrypted disk still needs its passphrase after a power cut, unless the administrator has set up another reviewed way to unlock it.

### Windows with WSL2

Inside Linux, enable systemd in `/etc/wsl.conf`, then allow lingering as on Linux. Windows also has to start the Linux distribution. Follow [OpenClaw's steps for starting before Windows login](https://docs.openclaw.ai/platforms/windows#gateway-auto-start-before-windows-login), which create a scheduled task for the Windows login that owns the distribution. If you use BitLocker with a PIN, someone has to enter it after every restart. Keep Windows from sleeping on mains power.

## 3. Restart drill

Run the drill before daily use, after every OpenClaw, Node.js or system update, and every three months.

1. Note the time. Restart the computer.
2. **Do not touch the computer.** On a Mac with FileVault, only unlock and sign in as the agent's login. Do not open a terminal.
3. Wait ten minutes. Send a new message from the owner's phone, for example "Reply with today's weekday."
4. Ask someone who is not approved to send a message too.
5. Only after that, connect and run the [health report](managed-agent.md#health-report).

| Result | Meaning |
| --- | --- |
| **PASS, unattended** | The owner got exactly one answer and nobody touched the computer. The other person got silence. |
| **PASS, needs a person** | The same, but someone had to unlock the disk or sign in. Name that person in the handover. |
| **FAIL** | No answer, two answers, an answer to the other person, or someone had to open a terminal. Keep the agent out of daily use. |

A gateway that is running now does not prove this drill. Compare its start time with the computer's: if it started hours later, someone or something else started it.

Then test a power cut once in a planned window: shut down normally, switch the power off and on at the wall, and repeat steps 2 to 5. Do not pull the plug from a running computer for this test.

## 4. If it does not come back

Check in this order: power and network, disk unlocked, agent's login signed in on a Mac, lingering on Linux, container runtime running, then `gateway status --deep --require-rpc`. Use the [WhatsApp recovery table](whatsapp.md#stop-and-recover) last. Do not start a second gateway by hand while the service is installed.

Sources, checked on 1 January 2027: [gateway service](https://docs.openclaw.ai/gateway), [Linux](https://docs.openclaw.ai/platforms/linux), [Windows](https://docs.openclaw.ai/platforms/windows). The maintainer has not run this drill on physical computers. See [validation](../../../VALIDATION.md).

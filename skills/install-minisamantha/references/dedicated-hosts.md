# Prepare a dedicated computer

Use a separate machine that can stay on. Keep the operator’s everyday computer as a client. A second login on a daily driver does not meet the dedicated-host requirement. Before any change, record the target OS, hostname, current login, responsible operator, recovery method, storage, power settings and the expected service account in a private handover.

## Choose a host

| Platform | Preparation | What must survive a restart |
| --- | --- | --- |
| macOS | Create a separate standard account for the agent. Enable FileVault and the firewall. Use a user-local Node installation. Verify the approved Docker runtime is available to this login. Keep personal iCloud and browser profiles off it. | A user LaunchAgent can require login. Verify FileVault unlock, Docker startup and the named gateway after cold boot. Test with the display off on mains power. |
| Linux | Use a maintained distribution with systemd. Create an unprivileged user with a private home. Use a compatible, preferably rootless, container runtime. Verify the user manager and per-user service environment. | Check the user service after logout and reboot. Decide explicitly whether a user service should run after logout. Enabling lingering is an administrator decision. Verify encrypted-disk unlock and container availability. |
| Windows | Use Windows 11 with updates, BitLocker where available and a dedicated standard Windows login. This kit uses **WSL2** with an operator-managed Linux distribution, systemd and an unprivileged Linux user. Run the POSIX commands inside Linux, under its home directory. | Validate that WSL and its user service actually start after a Windows reboot. A service inside WSL does not by itself start the distribution. Test sleep, sign-out and Windows updates. Keep the deployment supervised until recovery works. |

The upstream Windows app also supports other configurations. This kit depends on POSIX ownership, permissions and process groups. Do not run these scripts in native PowerShell, under a Windows-mounted home, or alongside a second gateway for the same account.

## Separate people, machines and identities

| Role | Access |
| --- | --- |
| Recovery administrator | Human-controlled recovery credentials, disk unlock and emergency shutdown. Keep a second recovery path independent of WhatsApp and the agent. |
| Operator | Named human account used for maintenance, approvals and monitoring. Keep remote login separate from the service login. |
| Owner agent | Standard user and private home, one named profile, one loopback port and one dedicated WhatsApp number. Start here. |
| Community agent, if needed | For a separate trust boundary use its own standard login, home, state, secrets, gateway, distinct reserved ports and distinct phone identity. Use a separate machine or VM for less trusted workloads. |

The first two roles can be held by the same human. Keep their privileges away from the runtime. Never give the model access to an administrator shell, SSH keys, a Docker socket, browser cookies, clipboard automation or the operator’s cloud drives. Docker group membership can confer host-level power. If the required sandbox cannot run with an acceptable privilege boundary, stop before linking WhatsApp.

One isolated profile per runtime is simplest. Check for collisions with all gateway and auxiliary ports. Never start multiple listeners or copy a linked session to a second instance. Owner and pilot rooms inside one gateway are routing compartments within one trust boundary. Keep confidential owner data out of a shared pilot.

## Preflight

From the repository root, run `python3 -B skills/install-minisamantha/scripts/check_host.py` on a fresh machine in its intended service login. This read-only script checks common administrator groups, available commands, configuration overrides, home and profile paths. It prints no host, path, login or environment values. Resolve each REVIEW item before provisioning. Group membership alone cannot establish effective privileges. The existing-profile warning is expected on an already configured machine. Preserve it and use a migration plan.

On Windows first check `wsl --status` and `wsl --list --verbose` in PowerShell. Use version 2 for the intended distribution. Confirm systemd inside Linux before service setup. On all platforms run these read-only commands in the intended POSIX login. Keep outputs private.

```sh
whoami
hostname
id
df -h "$HOME"
command -v git python3 node npm docker
python3 --version
node --version
npm prefix --global
docker version
```

Use Python 3.10 or later for the supported test matrix. Check the user, executable locations and service environment again after installation. On Linux and in WSL check `systemctl --user status` and `loginctl show-user "$USER" -p Linger`. A broken user bus is a blocker for unattended service use. Use an operator-approved, host-specific service procedure. Do not launch a second listener as a workaround.

## Remote maintenance over Tailscale

1. Keep local console access while enrolling the dedicated machine and a trusted operator device. Confirm both device names and owners in the tailnet. Use MFA, device approval where available, and narrowly scoped access grants. Only approved operators should reach the SSH service. Test denial from an unrelated device.
2. **Linux** can serve Tailscale SSH with both network access and a Tailscale SSH policy for the operator and target OS account. Require reauthentication for sensitive access. **macOS** can serve Tailscale SSH with the supported open-source CLI daemon. With a GUI build, use macOS Remote Login restricted to the human operator over the tailnet and restrict network reachability separately. **Windows** can use Windows OpenSSH Server over the tailnet or a local console. Do not assume the Windows Tailscale client supplies an SSH server.
3. For ordinary OpenSSH, restrict the listener with the host firewall, pin the independently verified host key and use a unique operator key. Do not enable public forwarding, SSH agent forwarding, shared logins, root access or blanket passwordless elevation. Test recovery before changing a working login method.
4. Keep the gateway bound to loopback with authentication. For a service on the SSH host, an example tunnel from the operator computer is `ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:29789:127.0.0.1:19789 operator@agent-host`. Replace the alias and remote port with the verified ones. Use the local end only on the operator computer. WSL and Windows have separate network contexts. Verify the host can reach the intended Linux loopback endpoint or use the local console.
5. Check the destination with `hostname` and `whoami`. Open the named service login only through the approved human maintenance process. Verify the gateway and a harmless owner exchange after reboot and after disconnecting SSH. Keep a physical stop path and document how to revoke remote access.

Continue with the [installation runbook](install.md). Review [platform guidance](https://docs.openclaw.ai/install), [Windows](https://docs.openclaw.ai/platforms/windows), [WSL systemd](https://learn.microsoft.com/windows/wsl/systemd), [Tailscale SSH limitations](https://tailscale.com/kb/1193/tailscale-ssh) and [gateway remote access](https://docs.openclaw.ai/gateway/remote).

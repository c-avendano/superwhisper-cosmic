# Superwhisper on Fedora COSMIC Atomic

Run [Superwhisper for Linux](https://superwhisper.com/linux) from the COSMIC app launcher, press **F9** to start and stop dictation, and paste into the focused editor. A systemd user service runs the daemon at graphical login. You can close the terminal after installation.

This unofficial community guide targets **Fedora 45 COSMIC Atomic, Wayland, x86-64, a US keyboard and Superwhisper 1.5.0**. It uses a user-local installation with no sudo, rpm-ostree layering, Homebrew packages or permanent changes to the base image. Superwhisper is distributed separately by its publisher.

## TL;DR (aka "AI agent go brrrrr")

Copy this prompt into an AI agent that can run commands on your computer.

```text
Install Superwhisper on my COSMIC Wayland desktop using
https://github.com/c-avendano/superwhisper-cosmic

Read the README, inspect the scripts and check my system for compatibility
before running the installer. Set up the desktop launcher, automatic startup,
COSMIC shortcuts (F9 to toggle dictation and Shift+Escape to cancel),
automatic paste and the clipboard notification filter.

Keep the installation user-local and reversible. Preserve my settings,
data and existing shortcuts. Ask before making privileged system changes.

Verify the installation, help me test dictation in a blank editor and
show me how to uninstall it.
```

<details>
<summary>Detailed prompt for more control</summary>

```text
Install Superwhisper on my Linux computer using
https://github.com/c-avendano/superwhisper-cosmic

Perform the installation directly wherever you have permission.
Read the README and inspect the scripts before executing them.

1. Check my distribution, CPU architecture, COSMIC Wayland session,
   keyboard layout and dependencies against the tested configuration.
   Explain any compatibility issues before proceeding.

2. Check for an existing installation. Preserve my preferences, credentials,
   history and downloaded models. Do not overwrite an existing setup.

3. Keep the installation user-local and easy to remove. Avoid sudo,
   package layering and changes to the immutable base. Explain any missing
   dependencies and ask before making privileged or system-wide changes.

4. Follow the README to install the COSMIC paste helper and notification
   filter. Keep other desktop notifications enabled.

5. Set up the app launcher, icon, terminal command and systemd user service
   for automatic startup at graphical login.

6. Check for shortcut conflicts. In COSMIC, bind F9 to toggle dictation and
   Shift+Escape to cancel. Ask me to choose alternatives if either is taken.

7. Check that the service is enabled and running, the app opens and the
   shortcuts are registered. Help me test recording, transcription and
   automatic paste in a blank editor with Do Not Disturb off.

8. Investigate failures and distinguish verified results from anything
   that still needs a live test. Summarize the changes and file locations.
   Explain how to uninstall while keeping my profile or deleting it.
```

</details>

## Before you install

- Use a regular user account in a live COSMIC desktop session. You need a working microphone, PipeWire, systemd user services and desktop portals.
- The tested system had Bash, Fedora's Python 3.15 with PyGObject, libxkbcommon, wl-copy, wl-paste and notify-send. The installer needs Python 3.14 or newer with Zstandard tar support. See the upstream release README for additional dependencies. The scripts do not install packages.
- Review [install.py](install.py), the [service](superwhisper.service) and the [virtual keyboard helper](cosmic_paste.py) before running them. The helper can send paste shortcuts to the focused app. Use a blank editor for the first test.
- This is a fresh-install procedure. If you already have the working desktop installation described here, keep it. The installer refuses to overwrite existing files. Stop any previous trial daemon before installing. Older trial profiles are separate and are not imported automatically.

## Install (like we did back in my day! We compiled our own packages and we liked it!)

Download and extract the repository ZIP from GitHub, then open a terminal in the extracted folder. Alternatively, clone it with Git.

```sh
git clone https://github.com/c-avendano/superwhisper-cosmic.git
cd superwhisper-cosmic
```

Run the installer once from that folder.

```sh
/usr/bin/python3 install.py
```

It downloads the x86-64 archive from the [official Linux releases](https://github.com/superultrainc/superwhisper-linux-releases/releases), checks its SHA-256 against GitHub's release metadata and verifies the original desktop helper against the tested version before modifying it. It installs the app, launcher, icon reference and uninstaller, then enables and starts the user service.

Open **Superwhisper** from the app launcher or run `~/.local/bin/superwhisper`. If `~/.local/bin` is on your PATH, just run `superwhisper`. The app uses the native executable. Python is used during installation and by integration helpers.

Choose your microphone and processing mode in Settings. Cloud processing sends audio for remote transcription. For offline use, download the required models. Review any microphone and input-control permission prompts.

## Set up COSMIC keyboard shortcuts

Open **COSMIC Settings → Keyboard → Keyboard Shortcuts → Custom Shortcuts**. Add the two commands printed by the installer. To print them again, run these lines in a terminal.

```sh
printf '%s\n' "$HOME/.local/bin/superwhisper record" "$HOME/.local/bin/superwhisper cancel"
```

| Key | Command to enter | Action |
| --- | --- | --- |
| F9 | First printed line | Toggle recording |
| Shift+Escape | Second printed line | Cancel recording |

Use the full paths from the terminal. Pick different keys if these are taken. Remove overlapping trial bindings. The installer leaves your existing COSMIC shortcuts untouched.

Focus a blank editor, tap F9, speak a sentence, then tap F9 again. Keep the editor focused until the text appears. Leave Do Not Disturb off for this test. After your next login, test F9 before opening Settings to verify automatic startup.

## Why the integration works

| Symptom during setup | Change in this installation |
| --- | --- |
| Settings opened with no options | The [launcher](superwhisper) uses the bundled run.sh environment. It starts the service if needed and waits for a successful status check before opening Settings. |
| F9 did nothing | The isolated application profile kept Superwhisper's shortcut entries outside COSMIC's active settings. Native desktop shortcuts now call the installed command with the same runtime directory as the daemon. |
| A literal v appeared | The original portal sent key symbols. A key-code attempt also left text on the clipboard. The COSMIC patch retains the app's focus and readiness checks and sends explicit modifiers through Wayland's virtual keyboard protocol. |
| A clipboard notification appeared when paste failed | Paste worked during a Do Not Disturb test. A [private notification filter](notify-send) suppresses the English “Copied to clipboard” summary from Superwhisper. Other notifications pass through. The test did not establish whether the popup itself caused the failure. |

The virtual keyboard helper supports Ctrl+V, Ctrl+Shift+V and Shift+Insert. It assumes a US V key position and requires the compositor to expose the virtual keyboard protocol. The filter can hide a genuine clipboard fallback. It does not change global notification preferences.

## Check the service and troubleshoot

```sh
systemctl --user is-enabled superwhisper.service
systemctl --user status superwhisper.service
~/.local/bin/superwhisper status
~/.local/bin/superwhisper doctor
journalctl --user -u superwhisper.service -n 50 --no-pager
```

- **No app window or service start failed.** Check the journal, then run `systemctl --user restart superwhisper.service`. If installation stopped after copying files, run `systemctl --user daemon-reload` followed by `systemctl --user enable --now superwhisper.service`.
- **Shortcut does nothing.** Try `~/.local/bin/superwhisper record` twice in a terminal to test recording independently of the desktop binding. Check for duplicate shortcuts.
- **Transcript missing.** Check History, then try manually pasting into a blank editor. The clipboard might contain older material. To see fallback notifications, rename the notification-filter directory under the installation and restart the service. Restore its original name and restart to re-enable filtering.
- **Download or helper hash check fails.** Check release availability and GitHub API limits. Do not bypass the check. New releases need a separate patch review.
- **Sharing logs.** Remove transcripts, account information and credentials before posting diagnostic output.

## Files and updates

| Location | Contents |
| --- | --- |
| `~/.local/opt/superwhisper/` | App, original desktop helper backup, patch and filter |
| `~/.local/opt/superwhisper/profile/` | Private configuration, history, credentials, models and caches |
| `~/.local/bin/` | superwhisper and superwhisper-uninstall |
| `~/.local/share/applications/com.superwhisper.Superwhisper.desktop` | Launcher using the official packaged icon |
| `~/.config/systemd/user/superwhisper.service` | User service for graphical login |

The profile redirects XDG application directories. This is not a security sandbox. The upstream update timer is omitted and the wrapper blocks the update command because upgrades can overwrite the patch. Check upstream releases manually for fixes and review compatibility before upgrading.

## Remove

Close Settings and remove both custom shortcuts in COSMIC Settings. Preview the paths, then uninstall.

```sh
~/.local/bin/superwhisper-uninstall --check
~/.local/bin/superwhisper-uninstall
```

The default uninstaller stops and disables the service and saves the profile in a timestamped directory under `~/.local/share/`. To delete the profile, history and downloaded models instead, run the following **in place of** the default uninstall command.

```sh
~/.local/bin/superwhisper-uninstall --purge
```

Delete the extracted repository separately if desired. Desktop permission grants may persist independently.

## Verification scope

The desktop setup was confirmed working on the configuration above. The reusable installer was tested in a temporary home using a local release fixture and simulated systemd commands. The test checked the patched helper, desktop entry, CLI and profile-preserving removal. A fresh online installation and automatic startup after a new login still need separate confirmation.

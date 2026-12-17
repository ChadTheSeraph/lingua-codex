# Sentinel Overlay — Test Plan & Sandbox Permissions Guide

## 1. Sample Log Files (`sentinel_samples/`)

| Sample | Purpose | Expected Behavior |
| --- | --- | --- |
| [`clean.log`](file:///c:/Users/<user>/OneDrive/Desktop/latin/sentinel_samples/clean.log) | 12 healthy `INFO` lines, zero default pattern hits | Header stays `Vigilans` (`watching`). Audit panel logs `Silentium (nothing found)`. |
| [`noisy.log`](file:///c:/Users/<user>/OneDrive/Desktop/latin/sentinel_samples/noisy.log) | 18 lines with `ERROR`, `FATAL`, `timeout`, `denied`, plus `WARN` | Flags 7 lines under `Monitum (warning)` and `Periculum (danger)` with timestamps, original lines, and plain-English glosses. Triggers one browser notification per flagged line (unless muted). |
| [`vanishing.log`](file:///c:/Users/<user>/OneDrive/Desktop/latin/sentinel_samples/vanishing.log) | 8 active worker lines (1 `ERROR`) for mid-watch removal testing | Initial load flags the `ERROR` line. Moving/renaming the file triggers `Reditus` retries 1/3, 2/3, and 3/3 (each with a visible `3s → 2s → 1s` countdown), then enters `Defectus` (`failed`). |

---

## 2. Step-by-Step Test Plan

1. **Compact Layout & Status Header**
   - Verify the dark `360 × 520` frame renders cleanly without horizontal overflow.
   - Confirm initial header shows `Quietus` with `paused · no log loaded` underneath.
2. **Clean Log & Live Append (`clean.log`)**
   - Load `sentinel_samples/clean.log` via **Pick Log File** (or drag-and-drop).
   - Confirm header switches to `Vigilans` (`watching`), mode pill shows `Live 2s` (if File System Access API is allowed) or `Manual` (if sandboxed), and audit panel shows `Silentium (nothing found)`.
   - Append a live line from PowerShell while watching:
     ```powershell
     Add-Content .\sentinel_samples\clean.log "$(Get-Date -Format o) ERROR [live-test] Simulated live disk error"
     ```
   - Confirm the new line is flagged within ~2 seconds (`Live 2s`) or immediately upon clicking **Refresh** (`Manual`).
3. **Noisy Log, Editable Patterns & Notifications (`noisy.log`)**
   - Load `sentinel_samples/noisy.log`. Confirm `Monitum` and `Periculum` entries appear with plain-English glosses and browser notifications fire (when granted and unmuted).
   - Click the bell icon to mute, then add `WARN` in **Patterns (Cribro)** and click **Add** (or press Enter). Confirm the two `WARN` lines in `noisy.log` are immediately flagged without triggering notifications while muted.
   - Click **Copy** and paste into Notepad to confirm the plain-text export includes header metadata, timestamps, Latin headings, glosses, and original lines.
4. **Mid-Watch Disappearance (`vanishing.log`)**
   - Load `sentinel_samples/vanishing.log` and confirm `Vigilans`.
   - Temporarily rename it mid-watch from PowerShell:
     ```powershell
     Rename-Item .\sentinel_samples\vanishing.log vanishing.log.bak
     ```
   - Wait for the next 2s poll (or click **Refresh** in Manual mode). Confirm three `Reditus` retries run with a visible `3s → 2s → 1s` countdown, followed by `Defectus` (`failed`) and a `Periculum` audit entry.
   - Optional recovery test: restore the file before retry 3 finishes (`Rename-Item .\sentinel_samples\vanishing.log.bak vanishing.log`) and verify a `Reditus` recovery entry restores `Vigilans`.
5. **Global Shortcut Hook (`toggleOverlay()`)**
   - Press `Alt+Shift+S` (when the window is focused) or run `window.toggleOverlay()` in DevTools.
   - Confirm the overlay collapses to the 56px status bar while continuing to watch, and expands back on the second call.

---

## 3. What Will Not Work in a Browser Sandbox (Needs "Install as App")

When pasted as an artifact inside an isolated browser/Claude chat iframe, standard web sandboxing restricts several desktop capabilities that require Claude Desktop's **Install as app** permission tier:

1. **Always-on-top floating window (`360 × 520`)**: Standard browser tabs and artifact panes cannot pin themselves above other Windows applications. Requires the desktop app window mode.
2. **OS-wide global keyboard shortcut bound to `toggleOverlay()`**: A webpage only receives keystrokes while focused (`Alt+Shift+S` local fallback). Binding a system-wide Windows hotkey while working in other apps requires the host app permission tier.
3. **Live 2-second disk polling via File System Access API (`showOpenFilePicker` / `getAsFileSystemHandle`)**: Cross-origin or `allow-same-origin`-restricted artifact iframes block `showOpenFilePicker()` with a `SecurityError` (and Firefox does not expose `showOpenFilePicker()`), so Sentinel Overlay falls back to `<input type="file">` + **Manual Refresh**. Installing as an app in Claude Desktop provides the top-level host runtime needed for automatic 2-second polling.
4. **Native Windows toast notifications (`Notification` API)**: Sandboxed artifact iframes often deny `Notification.requestPermission()` silently or block OS toast delivery. Requires **Notifications** permission at the installed-app tier.
5. **Automatic `navigator.clipboard.writeText()`**: Strict iframe `clipboard-write` policies may block one-click copy. Sentinel Overlay includes a manual `Ctrl+C` fallback drawer for sandboxed sessions, while the installed app tier allows seamless clipboard export.

> **Important reminder:** In Claude Desktop, **Install as app** permissions (always-on-top, global shortcut, notifications) reset after every app/artifact update—including your own edits—so re-grant them whenever you update the HTML.

---

## 4. After the Build (Claude Desktop Workflow)

1. Open a Claude chat, paste `sentinel_overlay.html`, and ask Claude to render it as an artifact.
2. Test it with `sentinel_samples/clean.log`, `noisy.log`, and `vanishing.log`.
3. In Claude Desktop (Windows), choose **Install as app** from the Share, title, or right-click menu.
4. Grant App permissions (**always-on-top**, **global shortcut** bound to `toggleOverlay()`, and **notifications**) when prompted.

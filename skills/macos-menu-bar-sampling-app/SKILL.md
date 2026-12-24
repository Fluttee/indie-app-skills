---
name: macos-menu-bar-sampling-app
description: Pitfalls in macOS menu bar apps that sample processes on a timer. Covers reading every process with `top` instead of a limited list, retrying without changing the sample size, and releasing SwiftUI content of a closed window so it stops updating. Use when building or reviewing a system monitor or any menu bar app with a reused settings window, or when totals per user or app look too low or jump after a slow sample.
---

# macOS menu bar app that samples processes

Verified 2026-12-24 on macOS 26 (Darwin 25.6), Swift and AppKit with SwiftUI content.

## Read every process with `top`

- **`top -n <limit>` does not save CPU.** Median CPU time over 8 interleaved runs with about 840 processes: 0.71s at 150, 0.72s at 500, 0.72s with no limit. Leave `-n` out.
- **A limit makes totals wrong.** With 793 processes, a limit of 500 missed about 756 MB in total, spread over many small processes. Totals per user or per app are the ones that suffer.
- **Never retry with a smaller sample.** A fallback that reads fewer processes after a timeout gives a lower total, and the next full sample then looks like a sudden increase. Retry the same command, or report the failure. (The false increase was worked out from the numbers, not reproduced.)
- Read stdout and stderr while the process runs. The full output is larger and can fill a pipe.

## Release the content of a closed window

A window kept for reuse (`isReleasedWhenClosed = false`) also keeps its `NSHostingView`, and SwiftUI content that observes the app state stays subscribed after the window closes.

- Keep the window, so it keeps its position. Build the hosting view when it opens and remove it after it closes.
- Remove it in `DispatchQueue.main.async` after `super.close()`, and only if the window is still not visible. The close can come from an event inside the content, and the user can reopen at once.
- Capture `self` weakly in the closure that builds the content.
- Settings content must keep its values in the app state, not in `@State`, which is lost on rebuild.
- Test it: hold the first hosting view in a `weak` variable, close, wait, expect `nil`. Then rebuild with the real view and expect the same window frame.

Not verified: how much memory this saves in a running app.

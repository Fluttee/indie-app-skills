---
name: macos-login-items-path
description: The exact System Settings path and localized pane names to quote when a macOS app asks the user to approve Open at Login (SMAppService requiresApproval). Since macOS 15 the pane is "Login Items & Extensions", not "Login Items". Use when writing a tooltip, alert or settings footer that sends the user to that pane, in any language.
---

# Quoting the Login Items pane in UI text

Checked 2026-12-01 on macOS 26.6 by reading the pane's own strings:
`/System/Library/ExtensionKit/Extensions/LoginItems.appex/Contents/Resources/Localizable.loctable` (a binary plist, read with `plistlib`; key `Login Items & Extensions` per locale).

## Path

- macOS 15 and later: **System Settings > General > Login Items & Extensions**. The pane now also lists extensions (its search terms include Extensions, Actions, Share menu, Finder, Password AutoFill).
- macOS 13 and 14: **System Settings > General > Login Items** (from memory, not re-checked on those versions).
- If the app supports macOS 14, the newer name still points the user to the right place (it starts with the old one). Prefer a button that opens the pane, `SMAppService.openSystemSettingsLoginItems()`, so the text matters less.

## Pane name by locale (macOS 26.6)

| Locale | Pane name |
|---|---|
| en | Login Items & Extensions |
| de | Anmeldeobjekte & Erweiterungen (Apple uses a non-breaking space before &) |
| es | Ítems de inicio y extensiones |
| fr | Ouverture et extensions |
| ja | ログイン項目と機能拡張 |
| ko | 로그인 항목 및 확장 프로그램 |
| vi | Mục đăng nhập & Phần mở rộng |
| zh_CN | 登录项与扩展 |

"General" in vi System Settings is "Cài đặt chung".

## How to check another locale or OS version

```python
import plistlib
d = plistlib.load(open('/System/Library/ExtensionKit/Extensions/LoginItems.appex/Contents/Resources/Localizable.loctable', 'rb'))
print({loc: t.get('Login Items & Extensions') for loc, t in d.items()})
```

On an older macOS the file or key may differ: search the appex with `rg -a -l "Login Items"`.

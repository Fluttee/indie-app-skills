---
name: notion-page-edit-in-chrome
description: Edit a Notion page through Claude in Chrome when the Notion connector is not signed in. Covers pasting Markdown as real blocks, uploading images without the file picker, putting the cursor in the right block, selecting and deleting a range of blocks, backing up the page first, and checking that the edit was saved. Use when the owner gives a Notion link and asks to update it in the browser, or says "sửa qua trình duyệt".
---

# Edit a Notion page in Chrome

Checked 2026-12-25 on app.notion.com. The markup changes: recheck the selectors when a step finds nothing.

## Before editing

- Read the existing sections and follow their pattern (sentence before the image, number of images per section, annotated or raw). Text and images that ignore the pattern get rejected.
- Back up: page menu (•••) > Copy page contents, then `pbpaste > backup.md`. Save the clipboard first and restore it after. Images come out as file names only. Check that the menu has Version history before deleting anything.

## Text

- Put the cursor in a block, then dispatch a `ClipboardEvent('paste')` whose `DataTransfer` has `text/plain` Markdown. Headings, lists, quotes, dividers, bold and inline code become real blocks. `text/html` collapsed everything into one block.
- A real click places the cursor, but `cmd+Right` jumped to another block. After the click, move the caret to the end of the block with a `Range` on the closest `[data-content-editable-leaf]`, and check the block's text before pasting.
- To add a paragraph after a bullet: caret at the end, Enter, Backspace, then paste.

## Images

1. Add a temporary `<input type="file" multiple>` to the page with JavaScript, find its ref, and fill it with `file_upload`.
2. Dispatch a paste event whose `DataTransfer` holds one or more of those files. The images land after the current block, in order.
3. Work from the bottom of the page up, so positions above do not move. The input disappears on reload.

## Delete a range

- Click an image, or click text and press Escape, to select the block. Extend with `shift+Down`, or scroll and shift-click the last block. Then Backspace.
- Blocks are virtualized: check both ends of the selection on screen before deleting. Selected blocks contain a `.notion-selectable-halo`.

## Check and pitfalls

- Verify in a new tab: headings, and `naturalWidth` of each image. Scroll, because blocks off screen are not in the DOM.
- Reloading the edited tab froze it several times (JavaScript calls hit the 45-second limit). Open a new tab and close the old one.
- Wait with the `computer` `wait` action, not a `setTimeout` in the page. JavaScript output is cut at 1,000 characters.

---
name: notion-page-edit-in-chrome
description: Edit a Notion page through Claude in Chrome when the Notion connector is not signed in. Covers pasting Markdown as real blocks, uploading images without the file picker, putting the cursor in the right block, selecting and deleting a range of blocks, backing up the page first, and checking that the edit was saved. Use when the owner gives a Notion link and asks to update it in the browser, or says "sửa qua trình duyệt".
---

# Edit a Notion page in Chrome

Checked 2026-12-25 on app.notion.com. The markup changes: recheck the selectors when a step finds nothing.

## Before editing

- Read the existing sections and follow their pattern (sentence before the image, number of images per section, annotated or raw). Text and images that ignore the pattern get rejected.
- Back up: page menu (•••) > Copy page contents, then `pbpaste > backup.md`. Save the clipboard first and restore it after. Images come out as file names only. Check that the menu has Version history before deleting anything.
- Copy page contents can be greyed out (2026-12-29). To read the whole page then, scroll the `.notion-frame .notion-scroller` in steps of about 400 px and collect each `[data-block-id]` once, sorted by its top + scroll offset. `get_page_text` returns only the blocks in the DOM.

## Text

- Put the cursor in a block, then dispatch a `ClipboardEvent('paste')` whose `DataTransfer` has `text/plain` Markdown. Headings, lists, quotes, dividers, bold and inline code become real blocks. `text/html` collapsed everything into one block.
- Rects from `getBoundingClientRect` or a `Range` are CSS pixels. The screenshot frame can be smaller (1408 px frame for a 1635 px `innerWidth`): multiply by frame width / `innerWidth` before clicking, or the click lands in another block. Check that `getSelection().anchorNode` is inside the target block before pasting.
- A real click places the cursor, but `cmd+Right` jumped to another block. After the click, move the caret to the end of the block with a `Range` on the closest `[data-content-editable-leaf]`, and check the block's text before pasting.
- To add a paragraph after a bullet: caret at the end, Enter, Backspace, then paste.
- Pasting Markdown into an empty text block replaces it. Pasting a Markdown list into an empty bullet keeps that empty bullet above the new items: delete it with Backspace twice (bullet to text, then gone), checking by block id (2026-12-29).
- To replace part of a sentence: click the block, select the phrase with a `Range`, check `getSelection().toString()`, then paste inline Markdown. The text around it stays, and `**bold**` is applied.

## Images

1. Add a temporary `<input type="file" multiple>` to the page with JavaScript, find its ref, and fill it with `file_upload`.
2. Dispatch a paste event whose `DataTransfer` holds one or more of those files. The images land after the current block, in order.
3. Work from the bottom of the page up, so positions above do not move. The input disappears on reload.
4. After a bullet list: caret at the end of the last bullet, Enter, Backspace (an empty text block), then paste the files there. The empty block is replaced, nothing is left over (checked 2026-12-29).
- A small screenshot (one phone) fills the page width when uploaded. To show it small without resizing in Notion, center it on a wider transparent canvas first (e.g. 1400 px wide for a 420 px phone).

### Replace an image

1. Scroll the old image into view, using its current position. Positions measured before an edit drift.
2. Click it for real and check it is the only selected image, by file name and `naturalWidth`. Stop if it is not.
3. Paste the new file: it lands right below, with the new block selected.
4. Wait about 7 s for the upload, click the old image, check again, then Backspace.

- Two images with the same file name are told apart by `naturalWidth`. A 2880 px upload is served at 2048 px.
- Capture the whole window at native size. A small crop enlarged to the page width looks blurry.

## Delete a range

- Click an image, or click text and press Escape, to select the block. Extend with `shift+Down`, or scroll and shift-click the last block. Then Backspace.
- Blocks are virtualized: check both ends of the selection on screen before deleting. Selected blocks contain a `.notion-selectable-halo`.

## Check and pitfalls

- Verify in a new tab: headings, and `naturalWidth` of each image. Scroll, because blocks off screen are not in the DOM.
- Reloading the edited tab froze it several times (JavaScript calls hit the 45-second limit). Open a new tab and close the old one.
- Wait with the `computer` `wait` action, not a `setTimeout` in the page. JavaScript output is cut at 1,000 characters, and output holding page HTML can come back as `[BLOCKED: Cookie/query string data]`: return only the text needed.

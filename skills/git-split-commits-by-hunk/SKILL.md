---
name: git-split-commits-by-hunk
description: Split one file's uncommitted changes into several commits from a script, without `git add -p` (interactive, not available to agents). Covers staging chosen hunks with `git apply --cached`, why a 1-line context puts a hunk in the wrong place without any error, and how to check the staged file before each commit. Use when several unrelated changes sit in the same file and each needs its own commit, or when asked to "commit each change separately".
---

# Split commits by hunk without `git add -p`

When two or more changes share a file (one stylesheet, one page), each commit should take only its own hunks. `git add -p` is interactive, so an agent stages hunks by building a patch and applying it to the index.

Verified 2026-12-03, git 2.52.0, a CSS file and an HTML file split into 5 commits.

## The trap: small context misplaces hunks silently

`git diff -U1` makes many small hunks, which is tempting for picking them one by one. But with one line of context, a hunk whose context is a common line (`  }`, `</div>`, a blank line) can match at the wrong place. `git apply --cached --recount` then applies it there **without an error**, because the context matched.

Seen: a `@media (prefers-reduced-motion)` rule from one hunk landed inside a different `@media (min-width: 960px)` block in the commit. The next commit "moved" it back, so the final tree was right and only the middle commit was broken (its animation turned off on wide screens).

## Steps

1. Check what is already staged first (`git diff --cached --stat`). The owner may have staged files on purpose, and they must not end up in your commit.
2. List hunks with the default context: `git diff -U3 -- <file> | grep '^@@'`. Pick hunk numbers per commit. Hunks that touch each other merge into one at `-U3`, so if two changes merge, split them in the editor instead (commit one, then add the other).
3. Stage the chosen hunks with the script below, using `-U3`.
4. **Check the staged file, not only the diff.** For each moved or added block, look at where it sits in the index version, for example `git show :<file> | grep -n -B6 '<first line of the block>'`. The diff can look fine while the location is wrong.
5. Commit, then list the hunks again. The numbers shift after each commit.
6. At the end, `git diff --quiet -- <paths>` should report nothing left, and each commit's `git show --stat` should only have insertions where you only added lines. A stray `-` block in an add-only commit means a hunk was misplaced earlier.

If a misplaced commit is already made and not pushed, reset back to the last good commit with `git reset <good-commit>` (mixed reset: the working tree is kept) and stage again with `-U3`. Ask before rewriting anything that is pushed.

## Script

```python
# stage_hunks.py <path> <comma-separated hunk numbers, 1-based>
import subprocess, sys
path = sys.argv[1]; keep = {int(x) for x in sys.argv[2].split(',')}
diff = subprocess.run(['git', 'diff', '-U3', '--', path],
                      capture_output=True, text=True, check=True).stdout
head, hunks = [], []
for line in diff.splitlines(keepends=True):
    if line.startswith('@@'): hunks.append([line])
    elif hunks: hunks[-1].append(line)
    else: head.append(line)
patch = ''.join(head) + ''.join(''.join(h) for i, h in enumerate(hunks, 1) if i in keep)
subprocess.run(['git', 'apply', '--cached', '--recount', '-'],
               input=patch, text=True, check=True)
print(path, 'staged hunks', sorted(keep), 'of', len(hunks))
```

New files are not in `git diff`. Stage them with `git add <path>` in the commit they belong to.

# Indie app skills

Agent skills for building, shipping and growing small apps: Flutter (Android, iOS, macOS, Windows), Supabase, Cloudflare Workers, store listings, ads and in-app purchases, SEO and launch.

Each skill is a lesson from shipping a real app. They are written for coding agents that read `SKILL.md` files, such as Claude Code.

## Layout

```text
skills/<name>/SKILL.md       # when to use it, the steps, the pitfalls
skills/<name>/references/    # longer details, loaded only when needed
skills/<name>/scripts/       # helper scripts, when a skill has them
```

## Install

With the [skills CLI](https://github.com/vercel-labs/skills), from your project folder:

```sh
# one skill into this project (.claude/skills/<name>)
npx skills add sown-oss/indie-app-skills --skill <name> -a claude-code
# for every project
npx skills add sown-oss/indie-app-skills --skill <name> -a claude-code -g
# later
npx skills check
npx skills update
```

Or copy a folder by hand: `skills/<name>` into `.claude/skills/<name>` of your project, or into `~/.claude/skills/<name>`.

The agent picks a skill from its `description`, so add only the ones that fit your stack.

## How the skills are written

- **Dated and versioned.** Facts say when and with which version they were checked (for example "checked 2026-11-30, Flutter 3.50.1").
- **Verified or marked.** What was not run on a device or read in the source says so ("not verified", "from the docs only").
- **Project-agnostic.** Placeholders such as `<bundle id>` and `<App Name>` stand in for real apps.
- **The owner decides.** "The owner" is the person the agent works for: steps that publish, pay or delete wait for their approval.

Platforms and store rules change often. Check the date on a fact before you rely on it.

## License

[MIT](LICENSE)

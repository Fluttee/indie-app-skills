# 1AppFlow

1AppFlow is a guided solution to move a mobile app from idea to production, starting with real market evidence and user feedback instead of building from assumptions alone.

## Flow

### 1. Brainstorming and idea validation (Business Analysis agent)

User writes down their app idea in the `docs/idea.md` file and AI will help clarify and validate it.

AI will research the market, competitors, pricing, distribution channels, and potential users using current, source-linked information from Google Search, Reddit, Hacker News, Product Hunt, G2, Capterra, Trustpilot, App Store, Google Play, GitHub issues, and other relevant sources where permitted.

AI will also collect and analyze user comments, reviews, feature requests, support discussions, and community posts. It should record what users like, dislike, misunderstand, request, work around, or abandon the product for. The analysis should consider the user's context, segment, pain severity, frequency, recency, and willingness to pay, not only sentiment or vote counts.

Competitor research should include 1-2 star reviews on G2, Capterra, Trustpilot, App Store, and Google Play where available. AI should analyze recurring complaints, product weaknesses, feature gaps, pricing, marketing approaches, and how competitors respond to customer problems, then turn those findings into product lessons and differentiation opportunities.

The Business Analysis agent should challenge the idea from multiple perspectives and produce a clear decision: `Build`, `Validate more`, `Pivot`, or `Do not build yet`. The decision must include supporting evidence, counter-evidence, open questions, and the smallest next experiment.

This validation approach is inspired by [1Founder.ai](https://1founder.ai/)'s multi-perspective boardroom, [Preuve AI](https://preuve.ai/)'s source-backed competitor and market analysis, [RawKit](https://www.rawkit.io/)'s supporting and refuting evidence, and [IdeaOne](https://ideaone.dev/)'s clear build decision and feasibility checks. 1AppFlow should use these patterns as decision support, not as a promise that AI can predict success.

Finally, AI will refine the idea and create a clear and concise app description in `docs/description.md`. Relevant user feedback should be linked to the product direction and kept available for later MVP and roadmap decisions.

### 2. Technical feasibility and architecture (System Architecture agent)

AI will help the user determine the technical feasibility and architecture of the validated app idea. This includes identifying the necessary technologies, frameworks, data model, integrations, privacy requirements, operational risks, and tools needed to build the app.

The agent will define the smallest useful MVP, including what must be built, what should not be built yet, the success event to measure, and any manual fallback that can be used to test the idea before full automation.

The plan-before-build and preview-first approach should follow the useful pattern described for [1FounderTool](https://1foundertool.com/): the founder describes the product, reviews and challenges the plan, lets guided agents prepare the work, and corrects a preview before publishing. The plan must remain understandable and exportable to the project workspace.

### 3. Wireframing, prototyping, UI/UX design and branding (Design agent)

From the idea in `docs/description.md`, the MVP scope, and user feedback, AI will ask the user about the preferred color palette, style, and brand tone. It will then create the app's visual identity, including color schemes, typography, and branding elements, and store it in `docs/design.md`.

Then AI will generate the screens and layouts for the app (using Pen.dev, Stitch,...), applying the visual identity from `docs/design.md`. This includes the app's structure, navigation flow, and UI mockups for each screen.

- `docs/wireframes.md`: screen list, layout notes, navigation flow (structure, in text)
- `docs/wireframes/*`: actual mockup files (image, HTML, json,... from Pen.dev, Stitch,...)
- `assets/`: shared design assets (icons, images, logos)

AI can also provide suggestions for improving the user experience based on observed user likes, dislikes, confusion, and complaints. Prototypes should include the main success, empty, loading, error, and permission states so the user can review a realistic preview before development.

### 4. Planning and project management (Project Management agent)

AI will assist in creating a project plan, including defining milestones, tasks, deadlines, validation experiments, acceptance criteria, and the user feedback that each task is intended to address.

AI can also help with resource allocation, risk management, and prioritizing feedback by user impact, severity, frequency, strategic fit, and feasibility. The project plan will be stored in the `docs/plan.md` file.

The detailed tasks will be stored in Jira/Notion/GitHub/Linear issues,...

### 5. Development and coding (Development agent)

AI will generate code for the app based on the approved plan, MVP scope, wireframes, prototypes, design assets, and relevant user feedback. Another AI will review the code and provide suggestions for improving quality, scalability, maintainability, security, and test coverage.

User can run the app, review the preview, and provide feedback to AI. Changes should be made in small, reviewable steps while preserving the project decisions and context.

Project memory should preserve decisions, assumptions, research, user feedback, and technical context across agents and sessions, similar to the shared-memory approach described by [StoicSoft](https://stoicsoft.com/how-it-works).

### 6. Testing and quality assurance (Quality Assurance agent)

AI will help create test cases and perform automated testing to ensure that the app is functioning correctly and meets the requirements. Testing should cover critical user journeys, accessibility, performance, privacy, permissions, error states, and the analytics needed to measure the first success event.

User can also run the app and provide feedback to AI for improvement. Bugs, user comments, and requests should be grouped by theme and linked back to the relevant issue or product decision.

The bug logs will be stored in the Jira/Notion/GitHub/Linear issues,...

### 7. Deployment and launch (Deployment agent)

Build and submit the app to the app stores (Google Play, Apple App Store) via CLIs after the user reviews the release checklist.

Also generate the app store listing, including screenshots, descriptions, and keywords.

Requires user approval and developer account, credentials, ownership, permission, privacy, analytics, and rollback information before publishing.

AI will analyze the rejection feedback and suggest or prepare fixes. The user must review and approve the changes before resubmitting the app to the stores.

The launch flow should connect the product, target audience, distribution, pricing, and next learning action, following the Build, Grow, and Earn connection described by [Foundable](https://foundable.com/blog/ai-business-builder). A generated build or published page is not proof of demand, quality, or revenue.

### 8. Marketing and user acquisition (Marketing agent)

AI will help create marketing posts targeting the validated user segment and using language found in real user discussions. It can find relevant posts and comments where people are looking for a solution, draft respectful replies, and keep an outreach queue with source links and follow-up results.

The user must approve external posts, comments, messages, emails, and campaigns before sending. Outreach should be relevant, paced, and non-spammy, with platform rules and community norms respected.

Tools such as Grok can help find public posts where people are actively looking for a solution similar to the app. Save the source link, explain why it is relevant, draft a helpful response, and record the follow-up result. Do not contact unrelated users, send repetitive replies, or post too frequently.

## Tools

### AI Agent

- Claude Code, Codex, and other agents with persistent project context, research capability, specialist review, and human approval checkpoints.
- The skill contract should define activation triggers, required inputs, artifacts read, tools and permissions, workflow, output schema, evidence rules, failure handling, approval points, and acceptance checks. See the [startup-validator skill](https://agentskills.codes/skills/startup-validator) for a reference pattern.

### Research

- Google Search, Reddit, Hacker News, Product Hunt, G2, Capterra, Trustpilot, App Store, Google Play, GitHub issues, and community discussions.
- Store source links, dates, quotes, user context, supporting signals, and counter-signals.
- [DemandProofHQ](https://www.demandproofhq.com/) for structured demand signals, competitor gaps, risk notes, action plans, and exportable evidence.
- [Preuve AI](https://preuve.ai/) for live-source research, competitor mapping, blind spots, and source-linked claims.
- [RawKit](https://www.rawkit.io/) for evidence boards, source-linked quotes, local-language research, and visible research gates.
- [IdeaOne](https://ideaone.dev/) for feasibility, monetization, weekend MVP scope, first-customer planning, and clear build decisions.
- [1FounderTool](https://1foundertool.com/) and [StoicSoft](https://stoicsoft.com/solo-founders) for plan-before-build, guided agents, previews, persistent memory, local-first ownership, and human approval of consequential actions.

### Version Control

- GitHub
- Commit the change after each task

### Project Management

- Jira, Notion, GitHub, Linear Issues,...
- Use MCP

### Design

- Stitch, Pen.dev,...

### Assets

- ChatGPT, Nano Banana,...

### Deployment

- Fastlane, App Store Connect, Google Play Console

### Marketing

- Landing pages, social media, email marketing, SEO, ASO
- User-comment discovery, respectful outreach drafts, feedback collection, and post-launch learning

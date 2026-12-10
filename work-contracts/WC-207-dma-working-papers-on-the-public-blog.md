# WC-207 - DMA Working Papers On The Public Blog

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-207 |
| Office | Platform IT Expert (INST-010), Skill 16 (Next.js Conversational Experience Engineering) and Skill 4 (Code Implementation) |
| Status | **IMPLEMENTATION AUTHORIZED by the Founder in the current session (2026-12-10)**, limited to the stories in Authority And Scope |
| Founder assignment | Current conversation, 2026-12-10: "you are authorized for this addition on demo with required and limited code change on landing page and no change in customer portal application after login" and "all to be pushed and will remove required stuff at required time" |
| Roadmap note | Not an item of `ROADMAP.md` (Founder Resolution FR-006). `ROADMAP.md` is not edited |
| Baseline | `origin/main` at `5de2785f` (merge of pull request #714, which carried WC-206) |
| Requirement ledger | [WC-207-requirements.yaml](./WC-207-requirements.yaml) |
| Builds on | [WC-206](./WC-206-dma-brainstorm-record-and-solution-architect-handover.md) |
| Constitutional basis | C-049, C-059 |

## Why This Contract Exists

WC-206 recorded the Digital Marketing Agent brainstorm as static pages under `strategy/dma-brainstorm/`. The Founder wants them readable on Demo, linked from the public blog, and removable later. Static pages with inline scripts cannot run under the site's nonce policy, so this needs a small, scoped change to the public site.

## Authority And Scope

| Story | What it delivers |
|---|---|
| S1 | The web image carries `strategy/dma-brainstorm/` at `/dma-brainstorm/` by one `COPY` line in `web/Dockerfile`. The pages stay in one place in the repository and are not duplicated under `web/` |
| S2 | The middleware serves `/dma-brainstorm/*` under its own closed policy (`default-src 'none'`, scripts, styles, images and fetches from this site only, inline scripts allowed, no framing, no form posts) and marks it `noindex, nofollow`. Every other route keeps the nonce policy unchanged |
| S3 | One new published blog article, "Designing a digital marketing professional: our working papers", with an optional `papersHref` that adds an "Open the working papers" link on the blog index and on the article page. The text says plainly that the papers are unfinished, figures are estimates, and prices are candidates and not offers |

Out of scope: the customer portal and every page after login, any API, schema, dependency, route outside `/dma-brainstorm`, the sitemap listing of the papers themselves, and any change to the papers' content.

The Founder decided that every page is published, including the cost, margin, price-guidance, legal-risk and partner pages. The Founder will remove pages at the time of his choosing. **To remove them:** delete the `COPY` line in `web/Dockerfile`, the `/dma-brainstorm` branch in `web/middleware.ts` and the article entry in `web/config/blogs.ts`; to remove only some pages, delete those files from `strategy/dma-brainstorm/` and their links in `index.html`.

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC207-R001 | The built web image serves every file of `strategy/dma-brainstorm/` under `/dma-brainstorm/` with status 200, and the hub links resolve to files that exist |
| WC207-R002 | `/dma-brainstorm/*` answers with the closed policy and `noindex, nofollow`; `/blogs` and every other route keep the nonce policy; the pages run in a real browser under that policy with no policy violation and no page error |
| WC207-R003 | The public blog index and the new article link to `/dma-brainstorm/index.html`, and the article states that the papers are unfinished and that prices are candidates, not offers |
| WC207-R004 | No customer-portal route, API, schema, dependency or other public route changes |

## Risks And Honest Limits

- The papers are public on Demo with margin floors, price guidance and legal notes. This is the Founder's decision above, recorded here.
- The closed policy allows inline scripts for these static pages only. They contain no user input except the `?id=` of the skill page, which is matched against the known skill list.
- `/dma-brainstorm/` without a file name is redirected by the site and does not show the hub; the link uses `index.html`.
- Demo reaches the Founder's reading only when the Founder starts Demo and the new image is deployed there.

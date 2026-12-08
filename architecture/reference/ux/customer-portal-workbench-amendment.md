# Customer Portal Workbench Amendment

**Document type:** Architecture Reference - UX amendment
**Office:** Platform IT Expert (INST-010), on Founder instruction
**Work Contract:** WC-205
**Status:** PROPOSAL. It is RATIFIED by Founder merge of the pull request that carries the build of WC-205. Until then the rules it names are unchanged
**Amends:** the Vocabulary Mandate for the hired professional's voice (C-042), WC-202 M4 (the guide), the agent identity rule, the Constitutional Color Rules for connected platforms, the WC-201 motion rule, WC-201 L5 and WC-202 M5 (long pages), and the Asset and Imagery Policy
**Unchanged:** `constitutional-ux-vocabulary.md` except as named, Emergency Stop requirements, the status colours, and every WC-200 to WC-204 rule not named below
**Constitutional basis:** C-001, C-023, C-026, C-042, C-049, C-059, C-063, C-065, C-071, C-076

## Founder Instruction

> "i don like Alex. This is not presenting customer choice. I want customer to name it as first step in trial or hire. I am your Digital marketing expert and you may name me of your choice, by default waooaw family calls me WOW-DMA"
> "language - you are communicating with customer all the time ... how it works shall be how i work ... maintain this tone everywhere"
> "You shall be excited, congratulating customer on their choice and demonstrate curiosity and thanks for opportunity ... all things that new joiner in corporate does"
> "Conversation shall switch from field to field and social platform connections and show a confirmation message in chat window even if customer not chatting there, it does clap, stars, flowers, heart like animated icon"
> "Connected social platforms shall display color"
> "each stage output is reviewed and approved by customer. superimpose this by creative way"
> "i am happy with this wireframe"

The approved design source is the wireframe in `workbench-poc/`. It is a design input and never a runtime.

## Amendments

| # | Ratified rule | Amended rule |
|---|---|---|
| Q1 | Vocabulary Mandate (C-042); WC-202 M4: the guide is written, not a person | **The hired professional speaks as "I" and addresses the customer as "you" everywhere in the workbench,** warm, thankful and curious, as a new colleague would be. The Guide is unchanged: a written helper with no invented history. Every statement about what the professional did, sees or will do is true of the platform; nothing is promised that the platform does not do |
| Q2 | A hired professional is known by its profession | **The customer may name their professional.** The default is the family name WOW-DMA. The name is plain text of 2 to 24 letters, numbers, spaces, full stops, apostrophes and hyphens, checked in the browser and on the server, and always shown escaped. It is kept with the hire, so the Founder and staff see the same name for that hire. The profession title stays visible beside the name. Naming is encouraged and skippable; "Rename me" is always available |
| Q3 | Honesty about gamification (C-049): no points, levels or invented figures | **Unchanged in substance, and now stated for what is allowed.** A stamp, a star or a short animation may picture an event that really happened (an answer saved, a section completed, an account connected, a stage approved). No points, levels, streaks, badges or invented figures. Animation is small, lasts at most two seconds, has a Celebrations switch, stops under reduced motion, plays no sound and never covers Emergency Stop. A celebration may be posted to the conversation even when the customer is not typing there |
| Q4 | Human Override (C-001); WC-197 approvals | **Every stage output of the monthly rhythm is reviewed and approved by the customer before the next stage begins.** The quest map is a view of approvals that exist. It never advances itself, never lights a stage without a record, and a stage with no record today shows "Coming up". The wireframe's sample-play control is never shipped |
| Q5 | Constitutional Color Rules; WC-201 motion rule (150 ms and 400 ms in the layout stylesheet) | **A connected platform may show its brand colour** as an accent bar and a logo tile; the brand colours are values in a token block, not images. Connection state is also said in text and an icon, never by colour alone. The status colours stay out of reach of every skin. The motion rule is extended to a dedicated celebration and quest stylesheet, bounded at two seconds, off under reduced motion |
| Q6 | WC-201 L5 and WC-202 M5: a long page becomes tabs or steps, with Back and Next | **Who am I is five slides with one forward control:** round arrows with progress dots and a position line. A page never shows two "next" actions; a button that opens another page is named for that page. A first-visit welcome panel has a close icon |
| Q7 | Asset and Imagery Policy | **One derived crop** of the existing family picture is added for the Digital Marketing avatar: head, neck and collar, the neighbour removed. No new generated art |
| Q8 | Emergency Stop: a small, quiet switch at the top right, never prominent | **Unchanged.** The promises slide explains it and may show a small decorative switch that is hidden from assistive technology and cannot be operated, so it cannot be mistaken for the real one |
| Q9 | Unchanged | Every WC-200 to WC-204 rule not named above |

## What Does Not Change

Emergency Stop keeps its place, size, 7:1 contrast and colour. The status colours cannot be set by any skin, palette, density or layout. Contrast floors stay at 4.5:1 for text and 3:1 for focus rings. No existing endpoint, schema, route, menu order, dependency or font changes; the one addition is a small store and endpoint for the professional's name. A person who does nothing meets a working portal with the default name.

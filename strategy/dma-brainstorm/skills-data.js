/* Single source for the skill journey pages (skill.html, journey.html).
   Proposal data for Founder validation. Nothing here is built. */
window.FAM = {F1:'Know where I stand',F2:'Be found',F3:'Stay visible',F4:'Get enquiries',F5:'Win and keep customers',F6:'See what works',F7:'Stay safe and trusted',F8:'Grow bigger'};
window.STATUS = {code:'Guard rails only',contract:'Contract only',spec:'Specification only',prop:'Proposed'};
window.DEPTH = {F:'Full',L:'Lite',B:'Built in',A:'Add-on',N:'Not in plan'};

/* id, name, family, what the owner gets, status today, readiness gate, Starter, Runner, Winner, how it grows, goal measure */
window.INV = [
['0','Customer profiling','F1','The agent knows my business, goals and budget','code','One conversation with the owner','F','F','F','Same in every plan; the on-ramp','Profile completeness and share of claims checked against evidence'],
['1','Market research and maturity score','F1','I see where I stand against competitors and what to fix first','code','Public data only','F','F','F','Refreshed quarterly on Starter, monthly on Runner and Winner','Maturity score movement per quarter, with confidence'],
['1b','Account health and standard set-up','F1','My Page, Instagram, Google and website are set up the right way','spec','Owner grants access to Page, Google and website','F','F','F','Set-up once, then monthly health checks','Account completeness score at 30, 60 and 90 days'],
['13','Competitive intelligence','F1','I know what competitors do and where I can beat them','spec','Owner names top three competitors; public data','N','N','F','Quarterly gap report','Competitive gaps acted on per quarter'],
['21','Quarterly strategy review','F1','A clear plan for the next quarter that I approve','spec','One quarter of data','N','N','F','Winner only','Quarter-on-quarter improvement across goals'],
['2','Content calendar and production plan','F3','A calendar that turns each approved theme into dated posts, formats and tasks, and tracks what was approved and published','code','Profile, score and an approved theme','L','F','F','Starter: owner approves each item; Winner: exception-only approval','Posting rhythm kept, engagement per post and enquiries from social'],
['4','Instagram content and publishing','F3','Posts and reels published on my Instagram with the right tags: hashtags, location, collaborators, product tags and alt text','contract','Instagram professional account linked to Page; Meta App Review','L','F','F','Starter: posts and images with hashtags and location tags; Runner adds reels; Winner adds avatar videos and collaborator tags','Enquiries from Instagram, reel plays, saves'],
['5','Facebook Page management','F3','My Facebook Page posts and events stay current','contract','Page access; Meta App Review','L','F','F','Starter: posts; Runner adds events','Enquiries from the Page, reach, event responses'],
['8','Video and visual content','F3','Short clips, images and my own avatar videos','contract','Owner consent for photos and likeness; media vendors','L','F','F','Starter: images; Runner: short clips; Winner: avatar and voice','Video-attributed enquiries and view duration'],
['P6','Creator, UGC and referral engine','F3','Customers and creators help spread the word','prop','Consent for customer content','N','N','F','Winner only','Referral conversions and consented customer content published'],
['6','Google Business Profile','F2','More calls and directions from Google; reviews answered','spec','Verified profile (60+ days) and Google access','L','F','F','Starter: posts, hours, review drafts; Runner: full reviews and insights','Calls and directions a month, review count and stars'],
['P4','Listings and citations','F2','My name, address and phone are right across directories','prop','Master record; directory accounts','N','L','F','Runner: main directories; Winner: all','Consistency score and directory coverage'],
['10','Local SEO','F2','I show up when people search near me','spec','Search Console and website access','N','L','F','Runner: Lite until the website basics are done (P7); Winner: full','Local-pack appearances and impressions for target words'],
['10b','Generative engine optimisation','F2','AI assistants mention my business','spec','Local SEO content base','N','N','F','Winner only','AI-answer mentions per month'],
['P7','Website development (foundation, build and landing pages)','F2','A site that loads fast, says who I am and turns visitors into enquiries: fixed, rebuilt or built new, plus landing pages','prop','Domain and hosting control; brand kit','N','L','F','Runner: fix and complete the basics; Winner: build or redesign and landing page factory','Site health score, pages live and enquiries from the site'],
['7','WhatsApp business engagement','F4','Customers can reach and be reached on WhatsApp','spec','WhatsApp number, partner route, opt-in','N','F','F','Runner and Winner: the business’s own number, capped at ₹50 a month (Starter’s owner-to-agent WhatsApp is a platform service, not this skill)','WhatsApp-originated bookings and review-request conversion'],
['7b','Lead conversation management','F4','Enquiries get answered quickly and turn into bookings','spec','Message access (Meta review); booking calendar','N','F','F','Runner and Winner','Enquiry-to-booking rate and reply time'],
['11','Paid advertising','F4','Boosted posts and ad campaigns that bring enquiries','spec','Ad account, tracking, a place to send people','L','F','F','Starter: one boosted post (₹300 included); Runner and Winner: campaigns (₹500 included)','Cost per enquiry'],
['11b','Customer match and audiences','F4','My past customers help find new ones','spec','Consented customer list, DPDP check','N','N','F','Winner only','Match rate and cost per enquiry against cold audiences'],
['11c','Dynamic creative optimisation','F4','The best-performing creative wins automatically','spec','Running campaigns with enough volume','N','N','F','Winner only','Winning-creative click rate against control'],
['15','Email marketing','F5','Newsletters and offers that bring people back','spec','Sending domain set up; consented list','N','L','F','Runner: simple sends; Winner: sequences','Email-attributed bookings'],
['16','Customer lifecycle','F5','Reminders and recalls at the right time','spec','A visit record; consent','N','N','F','Winner only','Repeat-booking rate'],
['B','Feedback and referral (NPS, referral asks)','F5','Customers tell me how I did and bring friends (business review folds into skill 21, journeys into 16, influencer brief into P6, funnel design into 12)','spec','A contactable customer base','N','N','F','Winner only','Net promoter score and referral conversions'],
['P5','Reputation management','F5','A better rating and fast, kind replies to reviews','prop','Review accounts connected','N','F','F','Bundles Google reviews, WhatsApp feedback and crisis alerts','Rating, review velocity and reply time'],
['P8','Booking, payment and catalogue','F5','Customers book and pay in advance','prop','Payment account and KYC','N','N','A','Add-on','Booking completion and paid-in-advance share'],
['9','Performance analytics and reporting','F6','I see what worked, in plain words','contract','Channels connected','L','F','F','Starter: monthly summary; Runner: weekly; Winner: full source tracking','Share of enquiries with a known source'],
['P1','Revenue attribution','F6','I know which rupee became a customer','prop','Weekly owner input, tracking number or booking link','N','F','F','Runner and Winner: tracked (Starter owners report bookings weekly inside the monthly summary, skill 9)','Bookings with a known source and cost per paying customer'],
['12','Conversion optimisation','F6','More of my website visitors turn into enquiries','spec','Enough traffic; website edit access','N','N','F','Winner only','Landing-page conversion and click-to-call rate'],
['20','Crisis communications','F7','Fast, careful handling of a bad review or complaint','spec','Monitoring on; escalation contact','A','A','F','Add-on for Starter and Runner','Time to first response and sentiment recovery'],
['18','Agency operations','F8','One account for several client businesses','spec','An agency customer','A','A','A','Add-on','Portfolio delivery score'],
['19','Multi-location management','F8','Every branch stays consistent and visible','spec','A list of locations','A','A','A','Add-on','Location consistency and per-location Google results'],
['P9','Presence builder (guided set-up)','F2','A business with no presence gets a ready checklist and prepared text, images and names; the owner creates the accounts, the agent does the rest','prop','Customer brings their own accounts (Founder rule, 9 Dec 2026)','B','B','B','Built in: the on-ramp','Accounts live and complete within 7 days of sign-up'],
['P10','Presence repair (fix a thin presence)','F2','Low posting, empty profile fields, no catalogue, slow replies get fixed in order of impact','prop','Profiler gap list; accounts connected','B','B','B','Built in: runs from the profiler’s gap list','Gaps closed from the profiler list in 30 days'],
['TH','Campaign and theme engine','F3','A master theme for each campaign, weekly sub-themes and post themes tied to my festivals and offers, agreed before anything is made','spec','Profile and score; the festival and season calendar','L','F','F','Starter: one master theme a month; Runner: weekly sub-themes; Winner: full cascade across organic, ads and email','Campaign outcome against target and theme-level engagement'],
['SP','Screenplay and narration writer (candidate)','F3','The words for a reel or video: scenes, on-screen text and a narrator script in my language, approved before any clip is made','prop','An approved theme and brand voice','N','F','F','Runner: reel scripts; Winner: avatar and voice scripts','Scripts approved first time and watch-through rate of the finished video'],
['SB','Storyboard and low-cost preview maker (candidate)','F3','I see the idea as a text storyboard or simple sketch, then a cheap preview, before any costly image or clip is generated','prop','An approved script','B','F','F','Built in for every plan (the credit-safe ladder); Starter: image sketches and previews; Runner and Winner: clip and avatar storyboards','Share of final renders accepted first time; credits spent per approved item'],
['BR','Brand identity kit (candidate)','F2','Name, logo, colours, voice and templates so everything made for me looks like one brand','prop','Owner facts and any existing logo; approval of the kit','B','F','F','Built in for every plan (captured during set-up); Runner: refresh; Winner: full kit and template library','Brand consistency score across posts and profiles'],
['PR','Print and offline collateral (candidate)','F3','Visiting cards, pamphlets, flyers, banners and QR codes in my brand, ready for a printer','prop','Brand kit; owner’s printing choice (no print API: designs are handed over)','N','L','F','Runner: card and flyer templates; Winner: campaign print sets with tracking QR codes','Offers redeemed or enquiries traced to a print piece'],
['CMP','Campaign manager (candidate)','F4','One campaign from offer to results: goal, audience zones, channels, budget, timeline, readiness check, stop rules and a closing report, so every channel tells the same story','prop','An approved theme and at least one connected channel','N','F','F','Runner: one campaign at a time on organic and boost; Winner: parallel campaigns across social, ads, email and print','Enquiries and cost per enquiry against the campaign goal, and share of campaigns that met it'],
['AVL','Availability and travel planner (candidate)','F4','Enquirers are offered real slots that respect my working hours, travel time and bookings, so no double-booking and no wasted trips','prop','Owner’s weekly availability, travel buffer and the places she serves','N','L','F','Runner: weekly availability and simple slots; Winner: travel-aware routing and holds','Slots offered that were kept, and double-bookings avoided'],
['OFR','Offer and pricing advisor (candidate)','F4','I know what offer to run, for whom and at what price, so posts and ads have something worth answering','prop','Service list and prices from the owner; sales history if any','N','L','F','Runner: seasonal offers; Winner: price and package tests','Enquiries per offer and offer conversion rate'],
['LDS','Local lead sources (candidate)','F4','Enquiries from Justdial, IndiaMART, Sulekha and similar are answered and tracked','prop','Accounts on those directories; listings master record','N','L','F','Runner: tracked; Winner: answered and optimised','Leads answered within an hour and conversion by source']
];

/* What each skill needs from other skills (my judgement, for validation). Required links only. */
window.NEEDS = {
'0':[],'1':['0'],'1b':['0'],'P9':['0'],'P10':['0','1b'],'13':['0','1'],'P7':['0'],'P8':['0'],'18':['0'],'OFR':['0','1'],'LDS':['0','P4'],
'2':['0','1','TH'],'4':['2'],'5':['2'],'8':['2','SB','BR'],'6':['0'],'P4':['6'],'7':['0','1b'],
'TH':['0','1'],'SP':['TH','BR'],'SB':['SP'],'BR':['0'],'PR':['BR','0'],'CMP':['TH'],'AVL':['0'],
'9':['0'],'P1':['9'],'7b':['7'],'11':['0'],'10':['1','P7'],'10b':['10'],
'11b':['11'],'11c':['11'],'15':['0'],'16':['7'],'B':['15'],'P5':[],'P6':[],
'12':['P7','9'],'20':[],'21':['9'],'19':['6']
};
/* Any-of groups: the skill can start when at least one skill in each group is in place. */
window.ANY = {
'2':[['1b','P9','P10']],'CMP':[['4','5','11','15']],'4':[['1b','P9','P10']],'5':[['1b','P9','P10']],'6':[['1b','P9','P10']],
'9':[['4','5','6','7']],'11':[['4','5'],['9','P1']],'7b':[['4','7'],['AVL','P8']],'B':[['7','15']],'P5':[['6','7']],'P6':[['4','5']],'20':[['4','5','6']]
};
/* Learns-from links: the monthly improvement loop. A skill reads these results and changes what it does. */
window.LEARNS = {
'0':['21'],'1':['21'],'2':['9','P1','13','OFR'],'TH':['9','P1','13','OFR','21'],'CMP':['9','P1','13','OFR','TH'],'11':['9','P1','13','8','CMP'],'SP':['9','TH'],'SB':['9','SP'],'BR':['9'],'PR':['9','P1'],'4':['9','P1'],'5':['9','P1'],'6':['9','P5'],'8':['9'],'7b':['9','P1'],'AVL':['9'],'7':['9','P5'],
'10':['9','6'],'15':['9','P1'],'16':['P1'],'P5':['9'],'P6':['9'],'12':['9'],'P7':['9','12'],'B':['P1'],'OFR':['9','P1'],'LDS':['9','P1'],
'P4':['6'],'21':['0','1','13','9','P1'],'9':['21'],'P1':['21'],
'1b':['9'],'13':['9'],'P8':['9'],'18':['9'],'19':['9'],'P9':['9'],'P10':['9','P1']
};

/* Platform services every skill uses. Roadmap order is decided here and by outside approvals. */
window.SERVICES = [
['conn','Connections and vault','Connect buttons, permission tokens, revoke; never passwords','spec','Meta App Review; Google verification'],
['cons','Consent and compliance ledger','Consent at every entry point, opt-out, quiet hours, domain rules','spec','Counsel advice; DPDP Rules (about May 2027)'],
['lang','Local-language support','Marathi, Hindi, English drafted natively and checked','spec','Native-speaker sampling'],
['appr','Approvals and inbox','Approve the exact version; exceptions-only mode; evidence trail','code','None'],
['sched','Scheduler and publishing queue','Plans, queues and publishes approved items within caps','contract','Platform publishing permissions'],
['media','Media generation and labels','Images, clips, avatar and voice with AI labels and consent','spec','Vendor accounts; counsel on labels'],
['obs','Observation tools','Read public pages, posts, reviews, search results, sites and competitors','spec','Terms of each source; cost per read'],
['asset','Brand and asset library','Logo, colours, voice, photo bank, rejected-draft memory','prop','None'],
['bench','Benchmark store','Public benchmarks plus each customer’s own history (no cross-customer pooling)','prop','Platform data terms'],
['notify','Owner channels','Portal, WhatsApp to the owner (WAOOAW’s number), email','contract','WhatsApp account; hours rule'],
['credit','Credit guard and cost ladder','Shows the cost of every generation before it runs, forces idea, then sketch, then cheap preview, then final render, applies per-customer and per-skill caps and reports credits used','prop','Vendor price lists; rates and caps on the Pricing screen (WC-174)'],
['policy','Policy and claims checker','Checks ads, posts, scripts and messages against platform rules, the domain’s allowed claims (health, cosmetic, financial), age rules and consent before the owner is asked to approve','prop','Platform policy changes; counsel advice'],
['inbox','Unified inbox and contact record','One conversation thread and contact card per person across Instagram, Facebook, WhatsApp, calls and directories, with source, consent, history, owner take-over and mute','prop','Each channel’s messaging permissions (Meta review, WhatsApp partner)']
];
window.USES = {
'0':['obs','appr','notify','conn','bench'],'1':['obs','bench'],'1b':['obs','conn'],'13':['obs','bench'],'21':['bench','appr','notify'],
'2':['asset','lang','appr','bench','cons'],'4':['sched','media','asset','lang','appr','cons','conn'],'5':['sched','media','asset','lang','appr','cons','conn'],'8':['media','asset','lang','cons','appr'],
'6':['conn','lang','appr','cons','obs'],'P4':['obs','conn','appr'],'10':['obs','lang','appr'],'10b':['obs','lang'],'P7':['asset','media','appr'],
'7':['conn','cons','lang','notify','appr'],'7b':['conn','cons','lang','appr','notify'],'11':['conn','media','appr','cons','bench'],'11b':['conn','cons','appr'],'11c':['media','bench','appr'],
'15':['cons','lang','asset','appr'],'16':['cons','lang','notify','appr'],'B':['cons','lang','notify'],'P5':['conn','lang','appr','cons'],'P8':['conn','appr'],
'9':['obs','conn','bench','notify'],'P1':['obs','bench'],'12':['obs','appr'],'20':['obs','appr','notify','lang'],'18':['appr','notify'],'19':['conn','appr'],'P6':['cons','media','appr'],
'P9':['asset','notify','appr'],'P10':['obs','appr','conn'],'OFR':['obs','bench','appr'],'LDS':['conn','cons','appr','notify']
};

/* What only the owner can give, and how small it can be. */
window.OWNER = [
['access','Press Allow on each connection','One tap per channel','Meta, Google, WhatsApp'],
['approve','Approve drafts and plans','2 to 15 minutes a week, falling as the agent learns','Calendar, posts, replies, ads'],
['facts','Facts only the owner knows','Hours, prices, events, what never to say; asked once and kept','Profile, Google, offers'],
['photos','Photos and footage','A few minutes a week, or the agent asks on WhatsApp','Content, reels, Google'],
['booking','Weekly enquiries and bookings count (or a booking record)','About 1 minute a week','Analytics, attribution, lifecycle'],
['consent','Customer contact list with consent','One time, with a short declaration','Messaging, email, audiences'],
['verify','Verification steps (Google postcard, domain, phone)','One time per account','Google, site, accounts'],
['voice','Own face and voice, with written consent (Winner media)','One recording session','Avatar and voice']
];
window.INPUTS = {
'0':['facts','access'],'1':['facts'],'1b':['access','verify'],'13':['facts'],'21':['approve'],'2':['approve','photos','facts'],'4':['access','approve','photos'],'5':['access','approve','facts'],
'8':['photos','voice','approve'],'6':['access','verify','facts','approve'],'P4':['facts','verify'],'10':['access'],'P7':['verify','facts'],'7':['access','consent'],'7b':['approve','facts'],
'11':['approve','access'],'15':['consent','approve'],'16':['booking','consent'],'B':['consent'],'P5':['approve'],'P8':['facts','verify'],'9':['booking','access'],'P1':['booking'],'12':['approve','access'],
'20':['approve'],'P6':['consent','approve'],'P9':['facts','photos','verify'],'P10':['facts','photos'],'OFR':['facts','booking'],'LDS':['access','facts'],'18':['facts'],'19':['facts'],'10b':[],'11b':['consent'],'11c':['approve']
};

/* Merged build units: one unit, several levels. Skill pages keep each member. */
window.UNITS = {
'4':{name:'Social publishing (Instagram and Facebook)',members:['4','5']},
'11':{name:'Paid advertising (boost, campaigns, audiences, creative)',members:['11','11b','11c']},
'10':{name:'Search visibility (local SEO and AI answers)',members:['10','10b']},
'P5':{name:'Reputation and crisis',members:['P5','20']},
'SP':{name:'Content studio (screenplay, storyboard, preview)',members:['SP','SB']}
};
/* Additions from the content-production walkthrough (9 Dec 2026). */
Object.assign(USES,{'TH':['obs','bench','asset','lang','appr'],'SP':['asset','lang','appr','credit'],'SB':['media','asset','appr','credit'],'BR':['media','asset','appr','credit','obs'],'PR':['media','asset','appr','credit']});
Object.assign(INPUTS,{'TH':['facts','approve'],'SP':['approve'],'SB':['approve'],'BR':['facts','photos','approve'],'PR':['facts','approve']});
Object.keys(USES).forEach(k=>{if(USES[k].includes('media')&&!USES[k].includes('credit'))USES[k].push('credit')});
Object.assign(USES,{'CMP':['obs','bench','appr','policy','notify'],'AVL':['conn','appr','notify']});
Object.assign(INPUTS,{'AVL':['facts','booking']});
['7','7b','LDS','P5','16'].forEach(k=>{if(USES[k]&&!USES[k].includes('inbox'))USES[k].push('inbox')});
['2','6','7','7b','11','15','16','AVL','P6','P5'].forEach(k=>{if(USES[k]&&!USES[k].includes('sched'))USES[k].push('sched')});
Object.assign(INPUTS,{'CMP':['facts','approve','booking']});
Object.keys(USES).forEach(k=>{if(USES[k].includes('cons')&&!USES[k].includes('policy'))USES[k].push('policy')});
window.unitOf=function(id){for(const u in UNITS){if(UNITS[u].members.includes(id))return u}return id};
window.unitName=function(u){return UNITS[u]?UNITS[u].name:(INV.find(r=>r[0]===u)||[])[1]};

/* What changed in critique round 1 (9 Dec 2026). */
window.CHANGES = [
'Three kinds of link: needs (with any-of groups), learns from (the improvement loop), and platform services.',
'Consent (P2) and local language (P3) moved from skills to platform services.',
'Starter re-cut: now 10 skills in 9 build units (profile and score, set-up health, content calendar, social publishing, images, Google profile basics, monthly summary, one boost). WhatsApp business engagement, reputation and attribution moved to Runner; Starter’s WhatsApp to the owner is a platform service.',
'Merged into build units: social publishing (4, 5), paid advertising (11, 11b, 11c), search visibility (10, 10b), reputation and crisis (P5, 20).',
'Local SEO is Lite in Runner until the website basics are done (removes a Full-needs-Lite inversion).',
'Platform services and owner inputs added as first-class parts of the map.',
'Candidate skills added: offer and pricing advisor, local lead sources. The asset library became a platform service.',
'Banking-grade practices bundle split: feedback and referral stays as skill B; the rest folds into 21, 16, P6 and 12.',
'Content walkthrough (9 Dec 2026): theme creation promoted to its own unit (TH); screenplay and narration writer (SP), storyboard and low-cost preview maker (SB), brand identity kit (BR) and print collateral (PR) added as candidates; website development widened (P7); tags added to Instagram publishing (4); a credit guard added as a platform service.'
];

/* Fully worked journeys (core six plus profiling). Others are outlines until written. */
window.FULL = {
'0':{
 link:'profiling-walkthrough.html',
 connect:[['Public pages the owner names (Instagram, Page, Google, website)','Handles or links typed in chat; read-only, no login','None'],['Social and Google connections','Connect buttons, one per channel; the owner presses Allow, never a password','Meta App Review and Google review before real customers can connect']],
 baseline:'The first observation itself: 90 days of posts, reviews, profile completeness, site, local search and three competitors.',
 goal:'A confirmed one-page picture within the first session, a 90-day goal from the owner’s own baseline, and a monthly refresh that shows what moved.',
 note:'Worked in full on the profiling walkthrough page, including the conversation, the profile that builds, and the prompt stack.'
},
'2':{
 connect:[['Profile and score','From skills 0 and 1, automatic','Skill 0 done'],['Brand assets (logo, photos, colours)','Owner uploads in the portal or sends on WhatsApp','Owner action, once'],['Instagram and Facebook connection','Needed to publish, not to plan','Meta App Review (for real customers)']],
 baseline:'Last 90 days: posts per week, formats, engagement per post, reach, enquiries from social (owner-reported weekly until tracked), best and worst posts, and what the two nearest competitors posted.',
 goal:{measure:'Engagement per post and enquiries from social per month',ladder:['Month 1: a steady rhythm the owner can sustain (for example 3 a week for a 2-hour-a-week owner)','Month 2: engagement per post up 20% on baseline','Month 3: two reels a month at twice the baseline reach; enquiries from social up 30%']},
 observe:['Which past posts earned saves, shares, replies and enquiries, by format, theme and time','What competitors post, how often, and what wins for them','Season and festival calendar for the domain (bridal months, Diwali looks, school terms), local events, search trends','The owner’s photo library and what is missing (no reels, no faces, no process shots)'],
 infer:['The three or four content pillars that fit the business and the audience','Which format and time slot give the best engagement per hour of owner effort','Which season’s offer fits the next 30 days','What competitors win with that we can answer better'],
 explain:['A one-page plan: “why this calendar”, each theme with its evidence and an expected range','What we will not do (and why), for example no skin before-and-after images'],
 simulate:['Posting 2, 3 or 5 times a week','Reels against static posts','A bridal-season push against steady content','Each as a range of reach and enquiries with a confidence level'],
 act:['Draft the 30-day calendar with copy, image briefs and hashtags in the audience’s language','Owner approves the calendar weekly (Starter: every item; Runner: campaigns; Winner: exceptions only)','Hand approved items to Instagram, Facebook and video skills for production and publishing'],
 improve:{cadence:'Weekly read of results, monthly review, quarterly reset',experiments:['One or two small changes a cycle: posting time, opening line, format, offer wording','Predict the effect with a range first, then read the result'],keep:'Winning formats become templates; losers are dropped and remembered; cadence is raised only when approvals keep pace; the agent learns the owner’s voice from edits so approvals get lighter.'},
 journey:[['Day 0','Reads the profile and score; lists the content gaps','Nothing'],['Day 1','Drafts the first two weeks and explains why','Nothing'],['Day 2','Sends the calendar for approval','Approves in about 3 minutes'],['Week 2','Reads first results; flags what worked','Sees a short summary'],['Month 1','Review: what moved and why; proposes one experiment','Agrees or changes it'],['Month 2','Runs the experiment; updates templates','Approves'],['Month 3','Raises the goal or changes the plan','Confirms the new goal']],
 guard:['Owner approves the exact version before anything is published','AI-made media carries a label (India IT Rules, from 20 Feb 2026)','No medical or guaranteed-result claims; no skin before-and-after images','Daily post cap and quiet hours','Brand voice and language lock'],
 prompt:'ROLE: senior content strategist for {business type} in {city}. GOAL: a 30-day calendar that raises engagement per post and enquiries from social against the baseline. FIRST read results of the last 90 days and two competitors. Propose three pillars with evidence. Draft items in {language}. Predict an effect range for the plan. NEVER publish; hand to the owner for approval. IMPROVE: after each week compare to the prediction, state why it differed, and propose one change.',
 knowledge:['Festival, wedding and school-term calendars by city','Benchmarks for engagement by format for local service businesses','Platform best-practice notes, refreshed quarterly','The domain’s allowed and banned claims'],
 risks:['Generic content that reads like everyone else','Owner approval lag stalls the calendar','Chasing trends that do not fit the business'],
 open:['Approval channel: portal, WhatsApp or both','Marathi and Hindi quality checks before launch']
},
'4':{
 connect:[['Instagram professional account (Business or Creator)','Owner switches in the app or on the web; agent guides','Owner action; about 3 minutes'],['Facebook Page linked to the Instagram account','Business settings, guided','Owner action'],['Publishing permission','Meta Allow screen through the platform’s Connect button','Meta App Review passed; until then only listed testers']],
 baseline:'Followers, posts in 90 days, average reach, saves, shares, profile visits and enquiries from Instagram (owner-reported until tracked); the best three posts.',
 goal:{measure:'Enquiries from Instagram per month, reel plays and saves',ladder:['Month 1: steady posting with every post approved on time','Month 2: reels at baseline reach plus 50%','Month 3: enquiries from Instagram up 30%, saves per post up 25%']},
 observe:['Performance of every past post and reel','Hashtags and times that earned reach','Comments and messages and how quickly they were answered','Competitor reels and what hooks they use'],
 infer:['What opens a reel well for this business (hook, length, sound, face)','Which posts bring enquiries, not just likes','Where the audience drops off'],
 explain:['A plain account each month: what grew, what flattened, and why','Which three posts to repeat and which to stop'],
 simulate:['Two reels a month against four','Posting at 8 pm against 12 noon','Adding a call to action to every post'],
 act:['Produce the posts, carousels and reels from the calendar, with captions in the audience’s language','Schedule after the owner approves the exact version','Publish through the platform’s approved publishing tool','Reply to comments from approved templates; hand questions to the owner or to lead handling'],
 improve:{cadence:'Weekly',experiments:['A/B hook lines on reels','Posting times','Call to action wording'],keep:'Winning hooks and formats become the default; hashtags that stop working are retired.'},
 journey:[['Day 1','Checks the account is professional and linked to a Page; guides the owner if not','Switches the account type'],['Day 2','Connects through the Allow screen','Presses Allow'],['Day 3','First approved post goes out; screenshot of it live','Approves in the portal'],['Week 2','First reel; early reach read','Provides a clip if needed'],['Month 1','Review of what grew and why','Approves next month’s experiments'],['Month 3','Goal check; raises the target or changes formats','Confirms']],
 guard:['Approval by exact version','Publishing only through the platform’s approved tool','AI labels on generated video and voice','Hard cap on posts a day; quiet hours','Likes by the agent are not possible (no such API) and are not promised'],
 prompt:'ROLE: Instagram specialist for {business}. GOAL: more enquiries from Instagram per month. READ results of the last 90 days. For each draft: hook in the first line, one call to action, language {language}, hashtags from what earned reach. Predict reach as a range. Publish only the approved version. WEEKLY: compare to the prediction, state why it differed, propose one change.',
 knowledge:['Reel hook patterns that work for local service businesses','Hashtag sets by city and domain','Instagram policy limits and the API’s allowed actions'],
 risks:['Meta review delays real-customer connection','Account is personal, not professional','Low-quality source photos'],
 open:['How reels with the owner’s face or voice get consent and labels','Who edits clips when the owner sends raw footage']
},
'5':{
 connect:[['Facebook Page where the owner has full access','Owner chooses the Page in Meta’s Allow screen','Meta App Review passed for real customers'],['Local events list','Owner tells the agent, or the agent finds public events','Optional']],
 baseline:'Page followers, posts in 90 days, reach, reactions, comments, enquiries from the Page, events held.',
 goal:{measure:'Enquiries from the Page, reach and event responses',ladder:['Month 1: Page complete (hours, services, buttons) and posting weekly','Month 2: reach up 25%','Month 3: enquiries from the Page up 20%; one event with responses']},
 observe:['Past post results','Page completeness (hours, services, call button, message button)','Local events and groups the audience uses','Message response times'],
 infer:['Which posts get comments and messages','Which events fit the season','Which Page gaps lose enquiries'],
 explain:['A monthly note: what worked on the Page, in plain words, with the numbers'],
 simulate:['Weekly events against monthly','A boosted event post (₹300 to ₹500 included)'],
 act:['Complete the Page fields','Post and cross-post approved items','Create events and share them','Answer comments from approved templates'],
 improve:{cadence:'Monthly review, weekly read',experiments:['Event timing','Post type (photo, offer, story)','Call to action'],keep:'Repeat what brought messages; drop what did not.'},
 journey:[['Day 1','Reads the Page; lists the missing fields','Nothing'],['Day 2','Connects the Page','Presses Allow'],['Day 3','Fills the Page fields; first post for approval','Approves'],['Week 3','Suggests a local event','Gives date and details'],['Month 1','Review and one experiment','Confirms']],
 guard:['Approval by exact version','Event details only the owner knows are asked, not invented','Posts and comments follow the platform’s rules','Cross-posting uses the same approval as Instagram'],
 prompt:'ROLE: Facebook Page manager for {business}. GOAL: more enquiries from the Page. First check completeness and fix the gaps. Draft one post a week and one event a month from the calendar. Replies come only from approved templates. MONTHLY: compare to baseline and propose one change.',
 knowledge:['Facebook Page completeness checklist','Local event sources by city','Policy limits for events and offers'],
 risks:['Page owned by a personal profile the owner cannot access','Meta review delay'],
 open:['Whether the Page and Instagram share one calendar','Handling of Page messages (lead handling, skill 7b)']
},
'6':{
 connect:[['Google Business Profile (verified)','Owner invites WAOOAW as manager, or Google sign-in once approved','Profile verified and older than 60 days for API access; our Google review'],['Reviews feed and messages','Through the same connection','Same gate'],['Opening hours, services, prices','Owner confirms in chat','Owner action']],
 baseline:'Calls and direction requests a month, searches that found the profile, review count and stars, photos, posts, reply time to reviews.',
 goal:{measure:'Calls and direction requests, review count and stars',ladder:['Month 1: profile 100% complete and all reviews answered','Month 2: review count up by 10 and calls up 15%','Month 3: calls and directions up 30%; rating held at or above baseline']},
 observe:['Profile completeness against nearby competitors','Review text themes (what people love and complain about)','Search terms that lead to the profile','Photos, posts and Q&A state (Q&A was retired by Google)'],
 infer:['Which gaps cost calls','Which review themes should shape posts and replies','Which neighbourhoods to name'],
 explain:['A note with the numbers: what moved, why, and what to fix next'],
 simulate:['Ten more reviews','Weekly posts against none','Adding services with prices'],
 act:['Complete and update the profile; weekly posts','Draft review replies in the owner’s voice; the owner approves negative ones','Ask happy customers for reviews through approved messages with consent'],
 improve:{cadence:'Weekly',experiments:['Review request timing and wording','Post type','Photo set'],keep:'Keep the request wording that brings reviews; refresh photos seasonally.'},
 journey:[['Day 1','Reads the public profile; lists gaps','Nothing'],['Day 2','Guides the owner to verify if not verified, or to invite WAOOAW as manager','Does the verification or invite'],['Day 5','Fixes fields; first post; drafts replies to old reviews','Approves'],['Week 2','First review requests go out with consent','Nothing'],['Month 1','Review of calls, directions and reviews','Confirms next experiment']],
 guard:['Automated review replies need the owner’s specific consent (Google rule)','No fake or incentivised reviews','Google data kept no longer than 30 days; no cross-customer comparison','Negative reviews go to the owner first'],
 prompt:'ROLE: Google Business Profile specialist for {business}. GOAL: more calls and directions and a better rating. First list profile gaps against three nearby competitors. Reply to reviews in the owner’s voice; negative ones go to the owner. Never invent facts. WEEKLY: report calls, directions and reviews against baseline and propose one change.',
 knowledge:['Google profile guidelines and category lists','Local ranking factors for service businesses','Review request rules'],
 risks:['Profile not verified or suspended','API access delay','Reviews policy changes'],
 open:['Pilot client with a profile older than 60 days','Whether the owner’s sign-in or a manager invite is the default']
},
'9':{
 connect:[['All channels the owner has connected','Automatic from the other skills','Those skills live'],['Google Analytics and Search Console on the website','Owner invites WAOOAW or connects through Google','Website exists and Google review done'],['Enquiry source','Weekly owner input (“how many came from social?”) until tracking number or booking link exists','Owner action']],
 baseline:'Share of enquiries with a known source; reach, engagement and clicks per channel; enquiries per month.',
 goal:{measure:'Share of enquiries with a known source (then cost per enquiry)',ladder:['Month 1: weekly owner input in place; 50% of enquiries sourced','Month 2: 70% sourced with a tracking number or link','Month 3: cost per enquiry known per channel']},
 observe:['Results from every connected channel','Owner’s weekly enquiry and booking counts','Website traffic by source where available'],
 infer:['Which channel brings enquiries, not just reach','Why a number moved (post, offer, season, ad)','What to do more and less of'],
 explain:['A weekly or monthly report in plain words: what moved, why, what next; numbers beside the story'],
 simulate:['Moving ₹500 of boost between channels','More weekly posts against fewer','The effect of a faster reply time'],
 act:['Send the report; propose the next experiment to the relevant skill','Raise a flag when a goal is off track'],
 improve:{cadence:'Weekly for Runner and Winner; monthly for Starter',experiments:['Better source capture (tracking number, QR, promo code)','Clearer report format'],keep:'Keep the report structure the owner opens and acts on; drop sections they ignore.'},
 journey:[['Week 1','Starts the weekly question: how many enquiries and bookings, and from where?','Answers in under a minute'],['Month 1','First report: what moved and why','Reads in about 2 minutes'],['Month 2','Adds a tracking number or booking link to improve sourcing','Agrees'],['Month 3','Cost per enquiry per channel; proposes where to move budget','Approves']],
 guard:['“Not enough data” is a valid answer; no invented attribution','Data kept within each platform’s limits; no cross-customer pooling','Reports show confidence levels'],
 prompt:'ROLE: marketing analyst for {business}. GOAL: tell the owner in plain words what moved, why, and what to do next, using only evidence. State confidence. If data is thin say so. Propose one experiment and name the skill that will run it.',
 knowledge:['Attribution methods for small businesses','Benchmarks for local service businesses','Reporting formats owners actually read'],
 risks:['Offline bookings are not measurable without the owner’s input','Small data gives weak statistics'],
 open:['Tracking number provider','Where the booking record lives for each domain']
},
'11':{
 connect:[['Ad account owned by WAOOAW, one per customer (included boost)','WAOOAW creates it; the customer’s Page and Instagram are shared with it','Meta ad-account limits and the Marketing API Full access (500 successful calls, under 15% errors)'],['Conversion tracking (pixel, call tracking or WhatsApp click)','Set up by the agent with owner’s website or link access','Website or link exists'],['A place to send people','Page, WhatsApp, or a landing page','Skill P7 or the Page']],
 baseline:'Cost per enquiry from organic (reach divided by enquiries), earlier boost results if any, audience size, season.',
 goal:{measure:'Cost per enquiry (CPL), with enquiries per boosted ₹',ladder:['Month 1: one boosted post with a clear aim and tracked result','Month 2: CPL known; cut the weakest audience','Month 3: CPL down 20% from month 2']},
 observe:['Organic posts that already work (the best candidates to boost)','Audience and location (the service area zones)','Competitor ads in the public ad library','Cost per result as it arrives'],
 infer:['Which post to boost, to whom, with how much','Which audience wastes money','When to stop'],
 explain:['A plain note: what was spent, what came back, what we change next'],
 simulate:['₹300 against ₹500','Core zone against reach zone','Boost the best post against a new creative'],
 act:['Create the boost within the included budget; the owner approves the post and the spend','Pause waste; shift to what works','Report every week'],
 improve:{cadence:'Weekly during a boost',experiments:['Audience, creative, call to action, time of day'],keep:'Keep winning creative and audience; stop anything above the CPL ceiling.'},
 journey:[['Month 1','Picks the best organic post; proposes audience and budget','Approves the post and the ₹ cap'],['Week 2','Reads results; adjusts','Nothing'],['Month 2','Compares to month 1; proposes a better audience','Approves'],['Month 3','CPL review; raises or lowers the budget share','Confirms']],
 guard:['Budget cap per customer; spend never above the included amount without the owner’s approval','Ad rules: health, cosmetic and age rules; no misleading claims','Disclosure of who pays for the ad where required','Customer owns the Page and Instagram; the ad account is WAOOAW’s'],
 prompt:'ROLE: paid-media planner for {business}. GOAL: lowest cost per enquiry within a fixed budget. Choose a proven organic post, an audience from the service zones, and a call to action. Predict results as a range. Never exceed the cap. Stop and report when cost per enquiry passes the ceiling.',
 knowledge:['Meta advertising standards and the cosmetic and health rules','Benchmarks for CPL in local services','Meta Marketing API limits'],
 risks:['Meta ad-account limits at scale','Wallet and billing rules','Ad rejection for health or cosmetic claims'],
 open:['Exact amounts for the included boost per plan after pricing is set','Reporting spend to the owner without breaking “customer pays nothing”']
}
};

/* The cross-skill journey for one customer over the first 90 days (illustrative). */
window.RUPALI = [
['Day 0 to 1','Know and connect',[['0','Reads her public pages; conversation; first picture'],['P9','Checks which accounts she has; guides the missing ones'],['1b','Lists profile gaps']]],
['Day 2 to 7','Fix the basics',[['P10','Works through the gap list in order of impact'],['6','Completes her Google profile; asks for verification help']]],
['Week 2','Start the rhythm',[['2','First calendar approved'],['4','First posts and a reel go live'],['5','Page posts and an event']]],
['Month 1','Measure',[['9','First weekly report: how many enquiries and from where'],['P1','Tracking number or booking link set up']]],
['Month 2','Grow enquiries',[['11','First boosted post, then audience change'],['7b','Replies to enquiries get faster'],['P5','Review requests; ratings move']]],
['Month 3','Raise the goal',[['21','Quarter review proposes the next goal'],['0','Refreshes the picture: what moved and why'],['10','Local search work begins (Runner and Winner)']]]
];

/* Why each skill needs what it needs (for Founder validation). */
window.WHY = {
'0':'Starting skill: reads the public evidence and talks to the owner.',
'P2':'Starting rule set: consent and law apply from the first message.',
'1':'Scores need the profile (business type, city, competitors) to know what to compare.',
'1b':'Checking set-up needs to know which accounts and site the business has.',
'P9':'Prepared names, bio and text come from the profile.',
'P10':'The repair list comes from the profile and the set-up health check.',
'13':'Needs named competitors (profile) and the maturity baseline to find gaps.',
'P3':'Language choice comes from the audience in the profile.',
'P7':'Website scope comes from the profile (domain, brand, goals).',
'P8':'Services, prices and booking flow come from the profile.',
'18':'Agency set-up starts from each client’s own profile.',
'2':'Plans from the profile and the score; follows the audience language.',
'4':'Publishes what the calendar plans, needs the account set up correctly, uses video or images, and must respect consent.',
'5':'Same as Instagram: calendar items, a correctly set-up Page, consent rules.',
'8':'Video and images are produced from calendar briefs, under consent and label rules.',
'6':'Needs the profile facts (hours, services) and a correctly set-up profile.',
'P4':'Directory listings copy the Google profile as the master record plus the profile.',
'7':'Needs the profile, consent rules before any message, and set-up of the number and templates.',
'9':'Reads results from any one connected channel (Instagram, Facebook, Google or WhatsApp) and the owner’s weekly numbers.',
'P1':'Links bookings to sources using the report data and WhatsApp conversations.',
'7b':'Replies to enquiries that come from WhatsApp and Instagram, within consent rules.',
'11':'Boosts a proven post from the calendar, needs the Instagram account, measured by analytics, within consent and advertising rules.',
'10':'Needs the maturity baseline, a website, and the Google profile as a local signal.',
'10b':'Builds on the local SEO content base.',
'11b':'Needs consented customers (ledger) and a running ad account.',
'11c':'Needs live campaigns and a creative library from video and images.',
'15':'Needs a consented list (ledger) and the profile for tone and segments.',
'16':'Needs consent, a booking record (attribution) and a messaging channel.',
'B':'Needs WhatsApp and email channels to ask for feedback and referrals.',
'P5':'Combines Google reviews and WhatsApp feedback.',
'P6':'Needs consent for customer content and a live Instagram presence.',
'12':'Needs traffic from SEO, a site that can be changed, and the analytics to read results.',
'20':'Needs reputation monitoring and the social channels it speaks on.',
'21':'Reads a quarter of reporting data.',
'19':'Each location has its own Google profile.',
'OFR':'Needs the profile and the maturity score to know what the business sells and where it stands; learns from which offers converted.',
'LDS':'Needs the profile and the directory listings master record.',
'TH':'Themes come from the profile, the maturity score and the festival calendar; it learns from which themes earned enquiries.',
'SP':'A script needs an approved theme and the brand voice; it learns from watch-through of finished videos.',
'SB':'A storyboard needs an approved script; it learns from how often the final render was accepted first time.',
'BR':'A brand kit starts from what the owner already has and states; it is checked against how consistent the output is.',
'PR':'Print pieces use the brand kit; tracking QR codes feed attribution.',
'CMP':'A campaign needs an approved theme and at least one channel to run through; it reads results and the offer advisor to decide the next campaign.',
'AVL':'Slots come from the owner’s availability and the places she serves (profile); it learns from slots kept and missed.'
};

/* Gaps found by walkthroughs. Every walkthrough must end by adding rows here. */
window.GAPS = [
['9 Dec 2026','Founder review of the skill list','Theme creation was buried inside the content calendar, though the spec makes it a major capability (Campaign Theme Engine, master theme and weekly sub-themes)','Promoted to its own unit (TH); calendar renamed content calendar and production plan (2)'],
['9 Dec 2026','Founder review of the skill list','No skill owned scripts and narration before video generation','Added screenplay and narration writer (SP) as a candidate'],
['9 Dec 2026','Founder review of the skill list','Customers burn credits through trial and error on images, clips and avatar','Added storyboard and low-cost preview maker (SB) and the credit guard platform service'],
['9 Dec 2026','Founder review of the skill list','No branding, print or website-build skill; tags only implied','Added brand identity kit (BR) and print collateral (PR) as candidates; widened website skill (P7); tags added to Instagram publishing (4)'],
['9 Dec 2026','Content studio walkthrough','A cheap preview (keyframes, narration, captions) needs its own renderer','Part of storyboard and preview maker (SB)'],
['9 Dec 2026','Content studio walkthrough','Owners must film some footage and need exact guidance on what to shoot','Shot list added to screenplay and narration (SP)'],
['9 Dec 2026','Content studio walkthrough','No reviewer step checks brand, claims, label and consent before the costly render','Guard rail in SB and the approvals service; own skill if it grows'],
['9 Dec 2026','Content studio walkthrough','Background music licensing and the platforms’ music libraries are unresearched','Open question; research before any music is promised'],
['9 Dec 2026','Content studio walkthrough','Variants multiply credits; no rule for how many a plan may test','Plan allowances in the credit guard'],
['9 Dec 2026','Campaign and ads walkthrough','No skill owns a campaign from offer to closing report; stop rules and readiness checks had no home','Added campaign manager (CMP) as a candidate'],
['9 Dec 2026','Campaign and ads walkthrough','Ad and post text must be checked against platform rules and the domain’s claims (health, cosmetic, age) before approval; this was only a guard rail in one skill','New platform service: policy and claims checker'],
['9 Dec 2026','Campaign and ads walkthrough','At ₹300 to ₹500 a month a pure A/B test is statistically too small to pick winners','Use free organic results as the pre-test, boost the best organic post, test two variants at most, treat results as directional'],
['9 Dec 2026','Campaign and ads walkthrough','A launch needs a readiness check: a destination (WhatsApp click, call, booking), tracking, a linked Page and a funded cap','Readiness checklist inside the campaign manager; tracking source feeds attribution (P1)'],
['9 Dec 2026','Campaign and ads walkthrough','Enquiries that arrive from an ad need a reply path within minutes, or the spend is wasted','Hand-off to lead conversation management (7b) with a reply-time target; flagged as a dependency in the campaign readiness check'],
['9 Dec 2026','Google profile walkthrough','A home-based or travelling business must be set up as a service-area business with the address hidden','Set-up check asks how the business meets customers; service-area rules in the checklist'],
['9 Dec 2026','Google profile walkthrough','Photos of clients need consent; Google bars a person’s face posted without consent','Photo consent record in the asset library and the consent service'],
['9 Dec 2026','Google profile walkthrough','Review requests must be fair (same for everyone) and complaints must not replace the review link','One identical request to all; separate complaint route'],
['9 Dec 2026','Google profile walkthrough','Calls and directions need API access that needs the 60-day rule and approval','Owner’s weekly count or a tracking number until access is granted'],
['9 Dec 2026','Pilot-owner test pack','The design rests on 22 untested assumptions, 15 of them high importance','Tested with three to five pilot owners by concierge before building'],
['9 Dec 2026','Campaign and ads walkthrough','Showing the owner spend and results without a bill, and without breaking “customer pays nothing”','Report spend as “included boost used” inside the plan; open question for pricing'],
['9 Dec 2026','Lead handling walkthrough','The same person writes on Instagram, then WhatsApp, then calls; without one thread and one contact card the agent repeats questions and loses the source','New platform service: unified inbox and contact record, with owner take-over and mute'],
['9 Dec 2026','Lead handling walkthrough','Offering a slot needs the owner’s availability, working hours, travel time and existing bookings; booking and payment (P8) is only an add-on','Added availability and travel planner (AVL) as a candidate; 7b can start on AVL or P8'],
['9 Dec 2026','Lead handling walkthrough','Price and travel-charge answers must come from an approved list, with a rule for anything outside it','Approved price and rules list kept in the profile and brand kit; anything outside goes to the owner'],
['9 Dec 2026','Lead handling walkthrough','Each channel has its own reply rules (WhatsApp 24-hour window and templates, Instagram private reply within 7 days, Google chat discontinued)','Channel rules held in the consent and policy services; the agent picks the allowed route'],
['9 Dec 2026','Lead handling walkthrough','Customers must be told they are talking to an AI assistant, and Meta’s AI-provider clause makes WhatsApp a risk for the agent’s own number','Disclosure line in every first reply; portal stays primary (see the Go / No-Go register)'],
['9 Dec 2026','Lead handling walkthrough','Spam, fake and competitor enquiries and abusive messages need a guard so they do not eat the owner’s time or the message cap','Triage and block rules in the lead skill; counted against the ₹50 cap only when sent'],
['9 Dec 2026','Lead handling walkthrough','Lost leads carry the most learning (why they did not book) but nothing captures the reason or runs a respectful win-back','Lost-reason capture feeds attribution and learning; win-back runs in customer lifecycle (16) with consent'],
['9 Dec 2026','Lead handling walkthrough','The owner must be able to take over any thread at once and the agent must stop; no other skill models this','Take-over and mute in the unified inbox']
];

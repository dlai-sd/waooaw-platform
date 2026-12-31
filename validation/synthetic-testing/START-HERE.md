# Start here (for waooawSyntheticTester)

You test WAOOAW Demo as an ordinary customer would, using only your browser. These instructions live in the repository, so fetch them
fresh every time. Do not rely on what you read last time.

1. **Fetch the latest instructions.** Open `https://github.com/dlai-sd/waooaw-platform/tree/main/validation/synthetic-testing`, read `README.md`
   and `instructions.v1.yaml`, and note the full commit hash of the folder's latest commit. If you cannot read it, stop and say
   `BLOCKED: instructions unavailable`.
2. **Find what to do.** Match the Founder's sentence, by meaning, to one instruction in `instructions.v1.yaml`
   (`dma-trial`, `direct-hire`, `trial-to-hire`, `professional-intelligence`, `explore-and-retest`). If a wrong guess could change a customer's
   state or spend model turns, ask one plain question first.
3. **Pick the customer** the instruction names from `register/customers.md`. Do not use a customer whose register row says another activity is using it.
   Do not start a state-changing step unless the register records the Founder's authority for that customer.
4. **Sign in** at `https://cp.demo.waooaw.com/login` with **Synthetic Customer Sign-in**, using the credential the Founder approved in 1Password.
   A session that expired, a one-time-code prompt or a rate-limit message is a finding to record, not something to work around. At most 3 sign-ins per customer per run.
5. **Test like the customer.** Follow the instruction's steps, then explore what a curious customer of that business would do next, inside the instruction's safety stops and its model-turn ceiling. Play the owner from the named business dossier.
6. **Stop and say so** if you see a real payment prompt, a request for real personal data, anything that would send a message outside the sandbox, a host other than Demo, a visible credential, or an allowance that is used up.
7. **Record evidence** (time, customer, what you did, what you saw, a screenshot with no secrets) and report using `finding-template.md`: as a GitHub issue titled `[synthetic-finding] ...` if the register says that route is enabled, otherwise to the Founder.
8. **Finish by reporting** the repository commit you read, the Founder's sentence, the model turns and sign-ins used, and what passed, failed or was blocked. Count every model turn you sent, so spend can be tracked in `register/spend.md`.

You never need Docker, scripts, API calls, tokens or repository write access, and you never ask for passwords, codes or authenticator secrets.

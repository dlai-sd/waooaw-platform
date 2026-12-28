# G-33: bounded decision item, the context identity of a lesson application (P4.7)

**Existing definitions.** The learning-assessment rules (`learning-assessment-rules.v1.json`) set `contextRequired: true`. `assess_improvement` compares a later outcome with the application's baseline only when the goal revision matches and the context is "known and equal"; an unknown context is never taken as equal. In code the context is an opaque string compared for equality (`lesson_assessment.py`). Nothing in an approved document says what the string is made from.

**Ambiguity.** Which facts about the business, the season, the budget or the channel make two applications comparable? Choosing them is a professional-measurement judgement, so engineering cannot choose them.

**Numerical example.** A lesson was applied on 1 Oct and its baseline weekly enquiries were 20. After applying it, the outcomes for November are 30. If both were made in the same context (same budget band, same channel mix), the rise of 10 is comparable. If the November budget doubled, the contexts differ and the assessment must say so (CONTEXT_DIFFERS) instead of crediting the lesson. Today both are INCONCLUSIVE, because no context is recorded.

**Recommended resolution.** The learning-assessment rules declare a closed list of context fact keys (data, not code); the context identity is a digest of the current values of exactly those keys at application time and at outcome time; a missing key makes the context unknown. The rule owner (CBA or Founder) chooses the keys; engineering builds only the digest and the recording, and builds nothing until the keys are declared. No existing decision is reopened.

# Listing recommendation — implementation plan (draft)

Status: the recommendation tool, deterministic ranker and UI are implemented.
A read-only listing endpoint and `HOUSING_PROVIDER=kg` adapter are also wired
and contract-tested (`docs/kg-listing-contract.md`), but the checked-in KG
still has no queryable listing graph, so the KG provider reports unavailable
until compliant listing triples are loaded. Fixture development uses
`HOUSING_PROVIDER=stub`. Implemented defaults for the open questions below:
near matches appear only when strict matches are fewer than three (capped at
three), the shortlist is capped by the tool `limit` (default 10), unavailable
listings are excluded, and legacy `search_housing` cards remain render-only.

## Goal

After learning what a customer wants, the assistant evaluates available
listings and presents a shortlist in a fixed, explainable order of fit.

The language model understands the conversation and explains results. It does
not retrieve listings, decide their order or invent reasons. Those steps run in
application code against facts from the knowledge database, so the same
criteria produce the same order and every statement about a listing can be
traced to stored data.

## Confirmed decisions

- Listing data already exists in the KG. No data-ingestion or fixture-building
  workstream is planned, but the first task must verify and document the
  queryable facts.
- Budget meaning is established through conversation, not assumed by the
  system. The agent must clarify the amount, period and what it includes where
  those facts are not already clear.
- The agent asks at least two clarifying questions before the first
  recommendation. This is a prompt guideline, not a server-enforced gate.
- If a recommendation set still contains more than 10 listings, the agent may
  ask up to five further narrowing questions.
- Listings with unmet or unverified requirements may appear only when there are
  very few strict matches, and must be visibly separated with their trade-offs.
- If the graph cannot answer a customer's criterion, the agent says so
  honestly. It must not substitute a proxy fact or imply the criterion was
  evaluated.
- `search_housing` is replaced for new conversations. There is one primary
  route to listings: recommendation.

## Current constraints

- The checked-in housing tools use `StubHousingProvider` and a small fixture.
  They can filter by location and budget but cannot rank listings by multiple
  criteria.
- The Python knowledge-agent service exposes showroom Q&A. Recommendation
  needs a separate read-only listing-retrieval path; the showroom answer
  endpoint is scoped to one house and uses an LLM, so it is unsuitable for
  comparing listings.
- The recommendation contract and ranker must work with the real KG schema,
  not assume that the showroom ontology and listing ontology have the same
  shape.

## Design

### Responsibilities

1. **Agent** — asks the required clarifying questions, extracts explicit
   criteria from the conversation, calls the recommendation tool, and describes
   the returned shortlist in the customer's language.
2. **KG provider** — translates criteria into graph queries and returns a
   bounded set of listing facts in a language-neutral shape. The graph schema
   stays behind this provider.
3. **Ranker** — pure application logic. Applies hard requirements, scores
   preferences, records reasons and produces a stable order.
4. **UI** — renders the structured result as an ordered list. The tool output,
   not the model's prose, determines the displayed order.

The provider and ranker implement the housing seam in `lib/housing/port.ts`;
the agent tool only maps input and output. Scoring policy does not live in the
graph or in a tool factory.

### Listing facts

The first implementation task is to map the listing data that already exists
in the KG into the provider contract. The mapping must record, for every
criterion the ranker claims to evaluate:

- the graph predicate or path that supplies the fact;
- its unit, currency and period;
- whether the value is confirmed, estimated or unknown;
- availability and last-verified time where they exist;
- whether a tour or detail reference exists.

The intended minimum set is:

- transaction type (rent/buy), price, currency and period;
- what the price includes, if the graph records it;
- district/location and availability;
- size, room and bathroom counts;
- supported amenities and other preference attributes;
- optional tour and detail references.

Unknown is represented as unknown. It is not equivalent to “no” and must not
be presented as verified. Criteria outside the supported vocabulary are
reported as unevaluable rather than silently ignored.

### Conversation and criteria

Before the first recommendation, the agent is guided to ask at least two
distinct, useful questions. Candidates include:

- rent or buy, when unclear;
- budget range, period and what it includes;
- preferred locations;
- household or space requirements;
- which requirements are mandatory and which are preferences.

It should choose the highest-value questions for the conversation rather than
follow a fixed form. If the customer has already volunteered an answer, that
topic does not need to be asked again; the agent should ask another useful
question so the two-question guideline is still met.

If the evaluated recommendation set still contains more than 10 listings, the
agent may ask up to five further questions to narrow it. These should be
targeted at the criteria that best separate the current results, asked
conversationally rather than as a form. The tool must therefore report the
total number of eligible listings, not only the subset rendered as cards, so
the agent knows whether narrowing is worthwhile.

The tool receives only criteria stated by the customer. It includes the
customer's budget basis, so the ranker can avoid comparing monthly rent with a
total purchase price or an inclusive budget with an exclusive price. Numeric
priorities are assigned by application policy from stated emphasis, not
generated by the model.

A criterion is hard only when the customer expresses it as a requirement.
Unsupported values fail validation or come back as unevaluable.

### Eligibility and ordering

The ranker separates three questions:

- **Eligible:** every hard requirement is known to be satisfied.
- **Near match:** something is unmet or cannot be verified. Hard-requirement
  violations are excluded from the main shortlist and may appear only in a
  clearly separated trade-offs group.
- **Fit among eligible listings:** weighted preference matches, with a
  confidence adjustment for missing facts. A sparse listing must not outrank
  a complete one just because it has fewer known facts to fail. Unknown
  preferences receive no positive credit.

Budget fit means fitting the budget the customer described. If only a maximum
is given, spending less is not automatically a better match. Ties use a fixed,
documented rule rather than database order.

Each item includes its position, matched facts and reasons linked to criteria,
unmet requirements and unverified requirements. A numerical score is internal
unless usability testing shows it helps.

Near matches are included only when strict matches are “very few” (threshold
to be decided). Constraints are never relaxed silently. If there are no
acceptable listings, the tool returns that outcome.

### Agent behaviour

- Ask the guided questions and establish budget meaning before the first
  recommendation. If more than 10 listings remain, offer targeted follow-up
  questions (up to five) before presenting an unnecessarily broad shortlist.
- Call the tool when the criteria are sufficient. There is no fallback to
  `search_housing`.
- Treat each call as a snapshot of the criteria known at that point. A change
  in requirements produces a new shortlist; older results remain historical.
- Preserve the returned order and report only facts and reasons returned by
  the tool. Do not promote an unverified feature into a match.
- If a requested criterion is not represented in the graph, say that it cannot
  be evaluated.
- When the tool reports no matches, ask which requirement could change. When it
  reports a failure, say the lookup failed rather than implying no listings
  exist.

### Replacing search

- Remove `search_housing` from the registered tool set and from the prompts in
  both languages.
- Update `get_property_details` and tour-tool descriptions that refer to
  “previous search_housing results”.
- Recommendation output becomes the source of listing ids for details and
  tours, and the source of property cards in the UI.
- Remove or repurpose the provider-level search path only after checking that
  recommendation retrieval does not depend on it. Leaving an unused tool
  implementation behind is not acceptable; leaving a provider primitive that
  still has a caller is fine.

## Work plan

### 1. Document the KG listing contract

Inspect the existing listing data, record the graph paths for each supported
fact and decide the availability/freshness rules. Produce a concrete mapping
from graph facts to the language-neutral provider shape. Confirm that every
criterion intended for scoring is backed by queryable data; anything unsupported
is removed from the vocabulary and handled honestly in conversation.

### 2. Build the ranker independently

Implement the pure ranking module and its tests using fixed listing facts
modelled on the KG contract. Cover complete and sparse listings,
hard-requirement violations and unknowns, budget basis and inclusions, ties,
empty results and trade-off separation. The result must expose the total
number of eligible matches separately from the rendered subset, so the agent
can decide whether the >10 narrowing path applies. This settles observable
behaviour before the endpoint is wired up.

### 3. Add KG retrieval

Add a read-only retrieval endpoint to the Python service and a provider
adapter in `lib/housing/`. It returns candidate facts and provenance, with
bounded results and timeouts. Retrieval failure, unsupported criteria, stale
data and “no candidates” remain distinct outcomes. Extend `npm run test:kg`
with contract tests; live checks stay opt-in.

### 4. Add the recommendation tool

Add the recommendation use case, tool schema, output validation, tool factory
and registration. Update the tool policy in English and Traditional Chinese.
Remove `search_housing` registration and references. Only offer the
recommendation tool when a provider can supply listing facts.

The two-question minimum and the up-to-five narrowing questions are prompt
guidance, not server-enforced gates. The tool still returns the total eligible
count so the model can recognise a broad result set and ask targeted follow-up
questions. No chat-scoped clarification state is required for this draft.

### 5. Render and verify

Render recommendation output in tool order using the existing property card
pattern, including reasons and unverified items. Label each shortlist with the
criteria snapshot it represents. Verify with ranker and contract tests,
unavailable and empty cases, both languages, then typegen, typecheck, lint and
build.

## Out of scope for this draft

- A learned ranking model or embedding similarity for free-text preferences.
- Saving a customer profile or shortlist to an account.
- Mortgage, affordability or investment advice.
- Automatic relaxation of constraints.
- Ingesting new listing data into the KG.

## Open questions

1. **Question cap:** is “up to five” in addition to the initial two, or five
   total? Does the >10 trigger count strict matches only, or strict plus
   near matches?
2. **Broad results after narrowing:** if more than 10 listings remain after the
   five follow-up questions, should the agent show the top 10, show all of
   them, or ask the customer to relax/change a requirement?
3. **Budget units:** for rent, what must the customer clarify — monthly rent
   only, or also management fees, parking and utilities? For purchases, is the
   comparison always total price? What should happen when the listing's price
   basis is unknown?
4. **Near-match threshold:** what does “very few” mean — fewer than three
   strict matches, zero, or a different number? How many near matches may be
   shown alongside or instead of the strict list?
5. **Shortlist size:** when there are 10 or fewer strict matches, should all of
   them be shown, or is there a separate display maximum?
6. **Old conversations:** tab-scoped chats may already contain
   `search_housing` tool results. Should those cards still render for
   historical messages while the tool is unavailable for new turns?
7. **Unsupported criteria:** when a customer asks about something absent from
   the graph, should the agent explain that it cannot be evaluated and continue
   with the rest, or ask a replacement question before recommending?
8. **Criteria changes:** after a shortlist is shown, should the agent recommend
   again automatically when preferences change, or only when the customer asks?

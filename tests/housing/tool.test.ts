import assert from "node:assert/strict";
import test from "node:test";

import { recommendHousingOutputSchema } from "@/lib/agent/tools/schemas";
import { createChatTools } from "@/lib/agent/tools";
import { StubHousingProvider } from "@/lib/housing/stub-provider";

test("registers recommendation instead of search and returns a valid payload", async () => {
  const tools = createChatTools({ housing: new StubHousingProvider() });

  assert.ok(tools.recommend_housing);
  assert.equal(tools.search_housing, undefined);

  const output = await tools.recommend_housing.execute!(
    {
      intent: "buy",
      budget: { max: 35_000_000, period: "total" },
      minBedrooms: 2,
      limit: 10,
    },
    {
      toolCallId: "tc1",
      messages: [],
      context: {},
    },
  );

  const parsed = recommendHousingOutputSchema.safeParse(output);
  assert.equal(parsed.success, true);
  if (!parsed.success) {
    return;
  }

  assert.equal(parsed.data.available, true);
  assert.equal(parsed.data.totalEligible, 2);
  assert.equal(parsed.data.items.length, 2);
  assert.deepEqual(
    parsed.data.items.map((item) => item.rank),
    [1, 2],
  );
});

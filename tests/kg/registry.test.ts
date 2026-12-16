import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";

import {
  SHOWROOM_TOURS,
  buildChatUrl,
  buildTourUrl,
  getShowroomScene,
  getShowroomTour,
  isSceneInTour,
  isTourSlug,
  resolveChatParams,
  resolveRequestContext,
  withLocalePath,
} from "@/lib/kg/showrooms";

function readHouseJson(filename: string) {
  const dataPath = path.join(
    process.cwd(),
    "knowledge-agent",
    "house-a-domain",
    "data",
    filename,
  );
  return JSON.parse(fs.readFileSync(dataPath, "utf8")) as {
    houses: Array<{ id: string; label: string; tourUrl: string }>;
    scenes: Array<{
      id: string;
      houseId: string;
      label: string;
      url: string;
    }>;
  };
}

test("registry matches KG house JSON tour URLs, labels, scenes and URLs", () => {
  const houseA = readHouseJson("house-a.json");
  const houseB = readHouseJson("house-b.json");

  assert.equal(SHOWROOM_TOURS.length, 2);
  for (const tour of SHOWROOM_TOURS) {
    const source = tour.houseId === "HOUSE-A" ? houseA : houseB;
    const house = source.houses.find((item) => item.id === tour.houseId);
    assert.ok(house, `missing house ${tour.houseId}`);
    assert.equal(tour.label, house.label);
    assert.equal(tour.tourUrl, house.tourUrl);

    const sourceScenes = source.scenes
      .filter((scene) => scene.houseId === tour.houseId)
      .map((scene) => ({
        sceneId: scene.id,
        label: scene.label,
        url: scene.url,
      }));
    assert.deepEqual(tour.scenes, sourceScenes);
  }
});

test("registry resolves slugs and rejects unknown/cross-house values", () => {
  assert.equal(isTourSlug("house-a"), true);
  assert.equal(isTourSlug("house-b"), true);
  assert.equal(isTourSlug("house-c"), false);
  assert.equal(getShowroomTour("unknown"), undefined);
  assert.equal(getShowroomTour("house-a")?.houseId, "HOUSE-A");
  assert.equal(getShowroomTour("house-b")?.houseId, "HOUSE-B");

  assert.equal(isSceneInTour("house-a", "A-SC01"), true);
  assert.equal(isSceneInTour("house-a", "B-SC01"), false);
  assert.equal(getShowroomScene("house-a", "B-SC01"), undefined);

  const invalid = resolveChatParams({ tour: "house-a", scene: "B-SC01" });
  assert.equal(invalid.invalidScene, true);
  assert.equal(invalid.context?.houseId, "HOUSE-A");
  assert.equal(invalid.context?.sceneId, undefined);

  const unknownTour = resolveChatParams({ tour: "house-z", scene: "A-SC01" });
  assert.equal(unknownTour.context, undefined);
  assert.equal(unknownTour.invalidScene, false);

  assert.equal(resolveRequestContext(undefined), undefined);
  assert.equal(
    resolveRequestContext({ tour: "house-a", scene: "A-SC01" })?.sceneId,
    "A-SC01",
  );
  assert.equal(
    resolveRequestContext({ tour: "house-a", scene: "B-SC01" })?.sceneId,
    undefined,
  );
});

test("URL helpers build canonical chat/tour handoff links", () => {
  const chat = buildChatUrl({
    chatId: "11111111-1111-4111-8111-111111111111",
    tour: "house-a",
    scene: "A-SC01",
  });
  assert.equal(
    chat,
    "/chat?chat=11111111-1111-4111-8111-111111111111&tour=house-a&scene=A-SC01",
  );

  const tour = buildTourUrl({
    tour: "house-a",
    chatId: "11111111-1111-4111-8111-111111111111",
    scene: "A-SC01",
  });
  assert.equal(
    tour,
    "/tour/house-a?chat=11111111-1111-4111-8111-111111111111&scene=A-SC01",
  );

  assert.equal(buildChatUrl({}), "/chat");
  assert.equal(buildTourUrl({ tour: "house-b" }), "/tour/house-b");
  assert.equal(withLocalePath("en", chat), chat);
  assert.equal(withLocalePath("zh-TW", chat), `/zh-TW${chat}`);
});

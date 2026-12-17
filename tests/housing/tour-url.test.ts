import assert from "node:assert/strict";
import test from "node:test";
import { listingTourUrl } from "../../lib/housing/tour-url";
import { SHOWROOM_TOURS } from "../../lib/kg/showrooms";

test("recommendation links open the matching localized showroom with chat", () => {
  for (const { tourSlug, tourUrl } of SHOWROOM_TOURS) {
    for (const url of [tourUrl, tourUrl.replace("livetour.", "tour."), tourUrl + "?index=1"]) {
      assert.equal(listingTourUrl(url, "zh-TW"), `/zh-TW/tour/${tourSlug}?chatOpen=1`);
      assert.equal(listingTourUrl(url, "en"), `/tour/${tourSlug}?chatOpen=1`);
    }
  }
  const other = "https://livetour.istaging.com/unknown";
  assert.equal(listingTourUrl(other, "zh-TW"), other);
});

import assert from "node:assert/strict";
import test from "node:test";
import { grouped } from "../src/format.mjs";

test("displays arbitrary-precision financial values without binary conversion", () => {
  assert.equal(grouped("-999999999999999999999999.00100"), "-999,999,999,999,999,999,999,999.00100");
  assert.equal(grouped("352583000000"), "352,583,000,000");
  assert.equal(grouped("2023-09-30"), "2023-09-30");
  assert.equal(grouped(null), "—");
});

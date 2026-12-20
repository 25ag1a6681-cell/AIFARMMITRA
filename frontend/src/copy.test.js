import test from "node:test";
import assert from "node:assert/strict";

import { getCategoryLabel, getVoiceNavigation } from "./copy.js";

test("category labels map to Telugu and English", () => {
  assert.equal(getCategoryLabel("Rice Blast", "te"), "వరి అగ్గి తెగులు");
  assert.equal(getCategoryLabel("Rice Blast", "en"), "Rice Blast");
  assert.equal(getCategoryLabel("unmapped", "te"), "unmapped");
});

test("voice navigation recognizes supported Telugu and English intents", () => {
  assert.equal(getVoiceNavigation("ఆకు పరీక్ష"), "detect");
  assert.equal(getVoiceNavigation("go to home"), "home");
  assert.equal(getVoiceNavigation("చికిత్స సమాచారం"), "treatments");
  assert.equal(getVoiceNavigation("hello there"), null);
});

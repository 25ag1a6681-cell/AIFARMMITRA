import test from "node:test";
import assert from "node:assert/strict";

import { getHealth, MAX_IMAGE_BYTES, validateImageFile } from "./api.js";

test("image validation accepts supported image formats and enforces the limit", () => {
  assert.equal(validateImageFile({ type: "image/png", size: 123 }), null);
  assert.equal(validateImageFile({ type: "image/svg+xml", size: 123 }), "Choose a JPEG, PNG, or WebP image.");
  assert.equal(validateImageFile({ type: "image/jpeg", size: MAX_IMAGE_BYTES + 1 }), "The image must be 10 MiB or smaller.");
  assert.notEqual(validateImageFile(null), null);
  assert.match(validateImageFile({ type: "image/svg+xml", size: 123 }, "te"), /చిత్రాన్ని ఎంచుకోండి/u);
});

test("health request returns the model's supported and unsupported classes", async () => {
  const originalFetch = globalThis.fetch;
  const health = {
    model_ready: true,
    supported_classes: ["Rice Blast"],
    unsupported_classes: ["Healthy Paddy"],
  };
  globalThis.fetch = async (url) => {
    assert.equal(url, "/api/health");
    return { ok: true, json: async () => health };
  };
  try {
    assert.deepEqual(await getHealth(), health);
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("health request reports service errors", async () => {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async () => ({
    ok: false,
    json: async () => ({ detail: "Database unavailable." }),
  });
  try {
    await assert.rejects(getHealth(), /Database unavailable/);
  } finally {
    globalThis.fetch = originalFetch;
  }
});

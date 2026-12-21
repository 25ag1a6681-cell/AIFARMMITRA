import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { createSeoPlugin, normalizePublicSiteUrl } from "./seo.js";

test("SEO metadata is omitted until a public HTTPS origin is configured", () => {
  assert.equal(normalizePublicSiteUrl(""), null);
  assert.throws(
    () => normalizePublicSiteUrl("http://mitra.example"),
    /HTTPS origin/u,
  );
  assert.throws(
    () => normalizePublicSiteUrl("https://mitra.example/path"),
    /without a path/u,
  );
});

test("configured origin generates canonical metadata and sitemap", () => {
  const plugin = createSeoPlugin("https://mitra.example");
  const html = plugin.transformIndexHtml("<head></head>");
  assert.match(html, /rel="canonical" href="https:\/\/mitra\.example\/"/u);
  assert.match(html, /property="og:url"/u);

  const outputDirectory = mkdtempSync(join(tmpdir(), "aifm-seo-"));
  try {
    writeFileSync(join(outputDirectory, "robots.txt"), "User-agent: *\nAllow: /");
    plugin.writeBundle({ dir: outputDirectory });
    const sitemap = readFileSync(join(outputDirectory, "sitemap.xml"), "utf8");
    const robots = readFileSync(join(outputDirectory, "robots.txt"), "utf8");
    assert.match(sitemap, /<loc>https:\/\/mitra\.example\/<\/loc>/u);
    assert.match(robots, /Sitemap: https:\/\/mitra\.example\/sitemap\.xml/u);
  } finally {
    rmSync(outputDirectory, { recursive: true, force: true });
  }
});

import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";

export function normalizePublicSiteUrl(value) {
  if (!value) return null;
  let url;
  try {
    url = new URL(value);
  } catch {
    throw new Error("VITE_PUBLIC_SITE_URL must be a valid HTTPS origin.");
  }
  if (
    url.protocol !== "https:"
    || !url.hostname
    || url.username
    || url.password
    || url.pathname !== "/"
    || url.search
    || url.hash
  ) {
    throw new Error("VITE_PUBLIC_SITE_URL must be an HTTPS origin without a path or credentials.");
  }
  return url.origin;
}

export function createSeoPlugin(value) {
  const siteUrl = normalizePublicSiteUrl(value);
  return {
    name: "ai-farm-mitra-seo",
    transformIndexHtml(html) {
      if (!siteUrl) return html;
      const tags = [
        `<link rel="canonical" href="${siteUrl}/" />`,
        `<meta property="og:url" content="${siteUrl}/" />`,
      ].join("\n    ");
      return html.replace("</head>", `    ${tags}\n  </head>`);
    },
    writeBundle(outputOptions) {
      if (!siteUrl) return;
      const outputDirectory = resolve(outputOptions.dir ?? "dist");
      writeFileSync(
        resolve(outputDirectory, "sitemap.xml"),
        `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>${siteUrl}/</loc></url></urlset>\n`,
      );
      const robotsPath = resolve(outputDirectory, "robots.txt");
      const rules = existsSync(robotsPath)
        ? readFileSync(robotsPath, "utf8").trimEnd()
        : "User-agent: *\nAllow: /";
      const withoutSitemap = rules
        .split(/\r?\n/u)
        .filter((line) => !line.startsWith("Sitemap:"))
        .join("\n");
      writeFileSync(robotsPath, `${withoutSitemap}\nSitemap: ${siteUrl}/sitemap.xml\n`);
    },
  };
}

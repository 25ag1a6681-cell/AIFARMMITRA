import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { createSeoPlugin } from "./seo.js";

const publicSiteUrl = process.env.VITE_PUBLIC_SITE_URL?.trim();

export default defineConfig({
  plugins: [react(), createSeoPlugin(publicSiteUrl)],
  server: {
    proxy: {
      "/api": "http://127.0.0.1:8000",
    },
  },
});

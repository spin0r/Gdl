import { defineConfig } from "vite";
import { svelte } from "@sveltejs/vite-plugin-svelte";
import tailwind from "@tailwindcss/vite";
import { resolve } from "node:path";
export default defineConfig(({ command, isPreview }) => ({
  root: "src",
  base: command === "build" || isPreview ? "/static/dist/" : "/",
  plugins: [svelte(), tailwind()],
  resolve: { alias: { $lib: resolve("src/lib") } },
  build: { outDir: "../dist", emptyOutDir: true },
  server: { proxy: { "/api": "http://127.0.0.1:10000" } },
}));

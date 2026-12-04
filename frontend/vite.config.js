import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [
    react(),
    {
      name: "bioastra-offline-console",
      apply: "build",
      generateBundle: {
        order: "post",
        handler(_, bundle) {
          const files = [
            ...new Set([
              "/index.html",
              "/favicon.svg",
              ...Object.keys(bundle).map((name) => "/" + name),
            ]),
          ];
          const worker = readFileSync(
            new URL("./offline-worker.js", import.meta.url),
            "utf8",
          );
          const hash = createHash("sha256").update(worker);
          for (const entry of Object.values(bundle))
            hash.update(entry.type === "chunk" ? entry.code : entry.source);
          hash.update(
            readFileSync(new URL("./public/favicon.svg", import.meta.url)),
          );
          this.emitFile({
            type: "asset",
            fileName: "offline-worker.js",
            source: worker
              .replace("__BUILD_ID__", hash.digest("hex").slice(0, 16))
              .replace("__BUILD_FILES__", JSON.stringify(files)),
          });
        },
      },
    },
  ],
});

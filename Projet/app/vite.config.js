import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";

const apiUrl = process.env.SIGN_LETTER_API_URL || "http://127.0.0.1:8000";
const appDirectory = fileURLToPath(new URL(".", import.meta.url));
const corpusDirectory = fileURLToPath(new URL("../corpus/", import.meta.url));

export default defineConfig({
  server: {
    host: "127.0.0.1",
    fs: {
      allow: [appDirectory, corpusDirectory],
    },
    proxy: {
      "/predict": apiUrl,
      "/ask": apiUrl,
      "/auth": { target: apiUrl, changeOrigin: false },
    },
  },
});

import { defineConfig } from "vite";

export default defineConfig({
  server: {
    host: "127.0.0.1",
    proxy: {
      "/predict": process.env.SIGN_LETTER_API_URL || "http://127.0.0.1:8000",
    },
  },
});

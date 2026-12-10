import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";

// En desarrollo (npm run dev) /api/ va al backend local; en Docker lo reenvía Nginx.
export default defineConfig({
  plugins: [vue()],
  server: { proxy: { "/api": "http://localhost:8000" } },
});

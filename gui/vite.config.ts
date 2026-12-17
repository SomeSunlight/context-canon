import { defineConfig } from "vite";

export default defineConfig({
  build: {
    rollupOptions: {
      onwarn(warning, warn) {
        const path = (warning.id ?? "").replace(/\\/g, "/");
        if (warning.code === "MODULE_LEVEL_DIRECTIVE" &&
            warning.message.includes('"use client"') &&
            /(?:^|\/)node_modules\/(?:antd|@ant-design\/icons)\//.test(path)) return;
        warn(warning);
      },
    },
  },
});

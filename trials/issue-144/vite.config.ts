import { defineConfig } from "vite";

export default defineConfig({
  build: {
    rollupOptions: {
      input: { technical: "index.html", ux: "ux.html" },
      onwarn(warning, warn) {
        // Ant Design also supports React Server Components. Both trial entries
        // are browser-only: this exact directive is redundant here.
        // Keep every other Rollup diagnostic visible.
        const path = (warning.id ?? "").replace(/\\/g, "/");
        if (
          warning.code === "MODULE_LEVEL_DIRECTIVE" &&
          warning.message.includes('"use client"') &&
          /(?:^|\/)node_modules\/(?:antd|@ant-design\/icons)\//.test(path)
        ) return;
        warn(warning);
      },
    },
  },
});

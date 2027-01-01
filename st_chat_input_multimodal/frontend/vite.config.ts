import { defineConfig } from "vite"
import react from "@vitejs/plugin-react-swc"

/**
 * Vite library build for a Streamlit Components v2 package.
 *
 * Streamlit loads the hashed ES module from frontend/build.
 */
export default defineConfig(({ mode }) => {
  const isProd = mode === "production"

  return {
    base: "./",
    plugins: [react()],
    define: {
      "process.env.NODE_ENV": JSON.stringify(mode),
    },
    build: {
      outDir: "build",
      sourcemap: !isProd,
      lib: {
        entry: "./src/index.tsx",
        formats: ["es"],
        fileName: "index-[hash]",
      },
    },
  }
})

import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#111827",
        signal: "#0f766e",
        alert: "#b91c1c",
        panel: "#f8fafc"
      }
    }
  },
  plugins: []
};

export default config;


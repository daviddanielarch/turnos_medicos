import react from "@vitejs/plugin-react";
import { VitePWA } from "vite-plugin-pwa";
import { APP_NAME } from "./src/brand";
import { defineConfig } from "vitest/config";

export default defineConfig({
    plugins: [
        react(),
        VitePWA({
            registerType: "autoUpdate",
            // Registered by src/pwa.ts, which also reloads onto a new version
            injectRegister: false,
            // Our own service worker (src/sw.ts), to handle web push. It sets
            // skipWaiting and clientsClaim itself, so src/pwa.ts can reload
            // onto a new version as soon as it takes over.
            strategies: "injectManifest",
            srcDir: "src",
            filename: "sw.ts",
            // badge-96.png is precached so notifications show it offline too
            includeAssets: ["favicon.png", "apple-touch-icon.png", "badge-96.png"],
            manifest: {
                name: APP_NAME,
                short_name: APP_NAME,
                description: "Turnos liberados en el Sanatorio Allende",
                lang: "es",
                start_url: "/",
                display: "standalone",
                background_color: "#f5f6fa",
                theme_color: "#f5f6fa",
                icons: [
                    { src: "icon-192.png", sizes: "192x192", type: "image/png" },
                    { src: "icon-512.png", sizes: "512x512", type: "image/png" },
                    // Full bleed with the mark inside the safe zone, for Android's shaped icons
                    { src: "icon-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
                ],
            },
        }),
    ],
    test: {
        environment: "jsdom",
    },
});

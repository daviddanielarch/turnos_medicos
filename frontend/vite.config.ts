import react from "@vitejs/plugin-react";
import { VitePWA } from "vite-plugin-pwa";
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
            includeAssets: ["favicon.png", "apple-touch-icon.png"],
            manifest: {
                name: "Turnos Médicos",
                short_name: "Turnos",
                description: "Turnos liberados en el Sanatorio Allende",
                lang: "es",
                start_url: "/",
                display: "standalone",
                background_color: "#f8fafc",
                theme_color: "#959de1",
                icons: [
                    { src: "icon-192.png", sizes: "192x192", type: "image/png" },
                    { src: "icon-512.png", sizes: "512x512", type: "image/png" },
                    { src: "icon-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
                ],
            },
        }),
    ],
    test: {
        environment: "jsdom",
    },
});

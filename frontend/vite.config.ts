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
            workbox: {
                // The API and Auth0 are always fetched from the network
                navigateFallbackDenylist: [/^\/api\//],
                // A new version takes over right away instead of waiting for every
                // tab to close; src/pwa.ts then reloads onto it. The plugin only
                // sets these itself when it injects the registration script.
                skipWaiting: true,
                clientsClaim: true,
            },
        }),
    ],
    test: {
        environment: "jsdom",
    },
});

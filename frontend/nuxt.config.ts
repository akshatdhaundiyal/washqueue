// https://nuxt.com/docs/api/configuration/nuxt-config
import { defineNuxtConfig } from 'nuxt/config'

declare const process: {
  env: Record<string, string | undefined>
}

export default defineNuxtConfig({
  compatibilityDate: '2024-04-03',
  devtools: { enabled: true },

  app: {
    head: {
      title: 'WashQueue — Smart Hostel Laundry Hub',
      meta: [
        { charset: 'utf-8' },
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        { name: 'description', content: 'Real-time hostel laundry telemetry and booking queue' }
      ],
      link: [
        { rel: 'preload', href: '/fonts/atkinson-hyperlegible-next-latin.woff2', as: 'font', type: 'font/woff2', crossorigin: 'anonymous' },
        { rel: 'preload', href: '/fonts/jetbrains-mono-latin.woff2', as: 'font', type: 'font/woff2', crossorigin: 'anonymous' }
      ]
    }
  },

  // Register Tailwind CSS module
  modules: [
    '@nuxtjs/tailwindcss'
  ],

  // Enable polling for Vite HMR inside Docker containers
  vite: {
    server: {
      watch: {
        usePolling: true
      }
    }
  },

  // Expose configuration keys to client/server
  runtimeConfig: {
    public: {
      supabaseUrl: process.env.SUPABASE_URL || '',
      supabaseKey: process.env.SUPABASE_KEY || '',
      apiBaseUrl: process.env.API_BASE_URL || 'http://localhost:8000'
    }
  }
})

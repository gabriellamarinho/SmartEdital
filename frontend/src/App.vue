<script setup lang="ts">
import { ref } from 'vue'
import { useRoute } from 'vue-router'
import { Menu } from 'lucide-vue-next'
import AppSidebar from '@/layout/appSidebar.vue'

const route = useRoute()
const collapsed = ref(false)
const mobileOpen = ref(false)
</script>

<template>
  <div class="min-h-screen flex bg-[#f6f7fb] text-slate-800">
    <AppSidebar
      :collapsed="collapsed"
      :mobile-open="mobileOpen"
      @toggle-collapse="collapsed = !collapsed"
      @close-mobile="mobileOpen = false"
    />

    <div class="flex-1 flex flex-col min-w-0">
      <!-- Header leve -->
      <header class="h-16 bg-white/80 backdrop-blur border-b border-slate-200 px-4 lg:px-8 flex items-center gap-3 sticky top-0 z-20">
        <button
          class="lg:hidden p-2 rounded-lg text-slate-600 hover:bg-slate-100"
          @click="mobileOpen = true"
        >
          <Menu class="w-5 h-5" />
        </button>
        <h1 class="text-base font-semibold text-slate-800">
          {{ route.meta.title || 'SmartEdital' }}
        </h1>
      </header>

      <!-- Conteúdo das abas -->
      <main class="flex-1 p-4 lg:p-8 max-w-5xl w-full mx-auto">
        <RouterView />
      </main>
    </div>
  </div>
</template>
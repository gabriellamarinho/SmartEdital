<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import {
  FileUp,
  ClipboardCheck,
  MessageSquareText,
  FolderCheck,
  FileText,
  PanelLeftClose,
  PanelLeftOpen,
  X,
} from 'lucide-vue-next'

const props = defineProps<{
  collapsed: boolean
  mobileOpen: boolean
}>()

const emit = defineEmits<{
  toggleCollapse: []
  closeMobile: []
}>()

const route = useRoute()

const navItems = [
  { to: '/importar', label: 'Importar Arquivo', icon: FileUp },
  { to: '/formulario', label: 'Formulário', icon: ClipboardCheck },
  { to: '/perguntas', label: 'Perguntas (RAG)', icon: MessageSquareText },
  { to: '/checkup', label: 'Checkup Docs', icon: FolderCheck },
  { to: '/atas', label: 'Resumo de Atas', icon: FileText },
]

const sidebarWidth = computed(() => (props.collapsed ? 'w-[76px]' : 'w-[248px]'))
</script>

<template>
  <!-- Backdrop mobile -->
  <div
    v-if="mobileOpen"
    class="fixed inset-0 z-30 bg-slate-900/20 backdrop-blur-[2px] lg:hidden"
    @click="emit('closeMobile')"
  />

  <aside
    :class="[
      sidebarWidth,
      mobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0',
    ]"
    class="fixed lg:sticky top-0 left-0 z-40 h-screen bg-white border-r border-slate-200 flex flex-col transition-all duration-300 ease-in-out shrink-0"
  >
    <!-- Topo da sidebar -->
    <div class="h-16 px-4 flex items-center justify-between border-b border-slate-100">
      <div class="flex items-center gap-2.5 overflow-hidden">
        <div class="w-8 h-8 rounded-xl bg-indigo-600 text-white flex items-center justify-center font-semibold text-sm shrink-0">
          SE
        </div>
        <span
          v-show="!collapsed"
          class="font-semibold text-slate-800 whitespace-nowrap tracking-tight"
        >
          SmartEdital
        </span>
      </div>

      <button
        class="hidden lg:flex p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 transition"
        :title="collapsed ? 'Expandir menu' : 'Recolher menu'"
        @click="emit('toggleCollapse')"
      >
        <PanelLeftOpen v-if="collapsed" class="w-4 h-4" />
        <PanelLeftClose v-else class="w-4 h-4" />
      </button>

      <button
        class="lg:hidden p-1.5 rounded-lg text-slate-500 hover:bg-slate-100"
        @click="emit('closeMobile')"
      >
        <X class="w-4 h-4" />
      </button>
    </div>

    <!-- Links -->
    <nav class="flex-1 p-3 space-y-1.5 overflow-y-auto">
      <RouterLink
        v-for="item in navItems"
        :key="item.to"
        :to="item.to"
        :title="collapsed ? item.label : ''"
        class="flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors"
        :class="
          route.path === item.to
            ? 'bg-indigo-50 text-indigo-700'
            : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
        "
        @click="emit('closeMobile')"
      >
        <component :is="item.icon" class="w-5 h-5 shrink-0" />
        <span v-show="!collapsed" class="whitespace-nowrap truncate">
          {{ item.label }}
        </span>
      </RouterLink>
    </nav>

    <!-- Rodapé -->
    <div class="p-3 border-t border-slate-100">
      <div
        v-show="!collapsed"
        class="px-3 py-2 rounded-xl bg-slate-50 text-xs text-slate-500"
      >
        RAG + Nemotron Ultra
      </div>
    </div>
  </aside>
</template>
<script setup lang="ts">
import { Info } from 'lucide-vue-next'
import { useEditalStore } from '@/stores/editalStore'

const store = useEditalStore()
</script>

<template>
  <section class="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs flex items-start gap-3">
    <Info class="w-5 h-5 text-indigo-500 shrink-0 mt-0.5" />
    <div class="text-sm text-slate-700">
      <p class="font-medium text-slate-800">
        {{ store.ativo ? 'O edital ativo ainda não foi extraído.' : 'Nenhum edital ativo.' }}
      </p>
      <p class="text-xs text-slate-500 mt-1">
        {{
          store.ativo
            ? 'Rode a extração na aba Importar para liberar esta tela.'
            : 'Envie e extraia um edital na aba Importar para usar esta tela.'
        }}
      </p>
      <p v-if="store.erro" class="text-xs font-medium text-rose-600 mt-2">{{ store.erro }}</p>
      <RouterLink to="/importar" class="inline-block mt-3 text-xs font-medium text-indigo-600 hover:underline">
        Ir para Importar
      </RouterLink>
    </div>
  </section>
</template>

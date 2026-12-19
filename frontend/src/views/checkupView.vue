<script setup lang="ts">
import { ref } from 'vue'
import { Upload } from 'lucide-vue-next'
import type { ItemChecklist } from '@/types/edital'

const itens = ref<ItemChecklist[]>([
  { id: '1', nome_documento: 'Documento de identidade (PDF)', obrigatorio: true, status: 'PENDENTE' },
  { id: '2', nome_documento: 'Comprovante de residência', obrigatorio: true, status: 'VALIDADO' },
])

function badgeClass(status: ItemChecklist['status']) {
  if (status === 'VALIDADO') return 'bg-emerald-50 text-emerald-700'
  if (status === 'INCONSISTENTE') return 'bg-rose-50 text-rose-700'
  return 'bg-amber-50 text-amber-700'
}
</script>

<template>
  <section class="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-4">
    <div>
      <h2 class="text-sm font-semibold text-slate-800">Checklist de documentos</h2>
      <p class="text-xs text-slate-500">Envie um PDF em cada item para conferência automática.</p>
    </div>

    <div class="divide-y divide-slate-100">
      <div v-for="item in itens" :key="item.id" class="py-4 flex flex-wrap items-center justify-between gap-3">
        <div class="space-y-1">
          <p class="text-sm font-medium text-slate-800">{{ item.nome_documento }}</p>
          <span class="inline-block text-[11px] font-medium px-2.5 py-0.5 rounded-full" :class="badgeClass(item.status)">
            {{ item.status }}
          </span>
        </div>

        <label class="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-200 text-xs font-medium text-slate-700 hover:bg-slate-50 cursor-pointer transition">
          <Upload class="w-3.5 h-3.5" />
          Enviar PDF
          <input type="file" accept=".pdf" class="hidden" />
        </label>
      </div>
    </div>
  </section>
</template>
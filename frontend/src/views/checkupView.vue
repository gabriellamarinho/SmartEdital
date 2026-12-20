<script setup lang="ts">
import { ref } from 'vue'
import { Upload } from 'lucide-vue-next'
import { api } from '@/services/api'
import type { ItemChecklist } from '@/types/edital'

const docId = ref('demo')
const erro = ref('')
const enviandoId = ref<string | null>(null)

const itens = ref<ItemChecklist[]>([
  { id: '1', nome_documento: 'Documento de identidade (PDF)', obrigatorio: true, status: 'PENDENTE' },
  { id: '2', nome_documento: 'Comprovante de residência', obrigatorio: true, status: 'VALIDADO' },
])

function badgeClass(status: ItemChecklist['status']) {
  if (status === 'VALIDADO') return 'bg-emerald-50 text-emerald-700'
  if (status === 'INCONSISTENTE') return 'bg-rose-50 text-rose-700'
  return 'bg-amber-50 text-amber-700'
}

async function enviarDocumento(item: ItemChecklist, e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return

  enviandoId.value = item.id
  erro.value = ''

  try {
    const formData = new FormData()
    formData.append('arquivo', file)

    const { data } = await api.post<ItemChecklist>(
      `/checkup/${docId.value}/${item.id}/upload`,
      formData,
      { headers: { 'Content-Type': 'multipart/form-data' } },
    )
    Object.assign(item, data)
  } catch (err: any) {
    erro.value = err?.response?.data?.detail || `Erro ao enviar "${file.name}".`
  } finally {
    enviandoId.value = null
    input.value = ''
  }
}
</script>

<template>
  <section class="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-4">
    <div>
      <h2 class="text-sm font-semibold text-slate-800">Checklist de documentos</h2>
      <p class="text-xs text-slate-500">Envie um PDF em cada item para conferência automática.</p>
    </div>

    <p v-if="erro" class="text-xs text-rose-600 font-medium">{{ erro }}</p>

    <div class="divide-y divide-slate-100">
      <div v-for="item in itens" :key="item.id" class="py-4 flex flex-wrap items-center justify-between gap-3">
        <div class="space-y-1">
          <p class="text-sm font-medium text-slate-800">{{ item.nome_documento }}</p>
          <span class="inline-block text-[11px] font-medium px-2.5 py-0.5 rounded-full" :class="badgeClass(item.status)">
            {{ item.status }}
          </span>
          <p v-if="item.observacao_validacao" class="text-xs text-slate-500">{{ item.observacao_validacao }}</p>
        </div>

        <label class="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-200 text-xs font-medium text-slate-700 hover:bg-slate-50 cursor-pointer transition">
          <Upload class="w-3.5 h-3.5" />
          {{ enviandoId === item.id ? 'Enviando...' : 'Enviar PDF' }}
          <input type="file" accept=".pdf" class="hidden" :disabled="enviandoId === item.id" @change="enviarDocumento(item, $event)" />
        </label>
      </div>
    </div>
  </section>
</template>
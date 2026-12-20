<script setup lang="ts">
import { ref } from 'vue'
import { FileUp } from 'lucide-vue-next'
import { api, getApiErrorMessage, TIMEOUT_LLM } from '@/services/api'
import type { AtaResumida } from '@/types/edital'

const arquivoAta = ref<File | null>(null)
const carregando = ref(false)
const erro = ref('')
const resumo = ref<AtaResumida | null>(null)

function onFile(e: Event) {
  const input = e.target as HTMLInputElement
  arquivoAta.value = input.files?.[0] || null
  erro.value = ''
  resumo.value = null
}

async function gerarResumo() {
  if (!arquivoAta.value) return
  carregando.value = true
  erro.value = ''

  try {
    const formData = new FormData()
    formData.append('arquivo', arquivoAta.value)

    const { data } = await api.post<AtaResumida>('/atas/resumir', formData, {
      timeout: TIMEOUT_LLM,
    })
    resumo.value = data
  } catch (err: unknown) {
    erro.value = getApiErrorMessage(err, 'Erro ao resumir a ata. Confira o endpoint POST /atas/resumir.')
  } finally {
    carregando.value = false
  }
}
</script>

<template>
  <div class="space-y-6">
    <section class="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-4">
      <div>
        <h2 class="text-sm font-semibold text-slate-800">Resumir ata de reunião</h2>
        <p class="text-xs text-slate-500">Extraia decisões, encaminhamentos, responsáveis e prazos.</p>
      </div>

      <label class="flex flex-col items-center justify-center border-2 border-dashed border-slate-200 hover:border-indigo-400 rounded-2xl p-8 cursor-pointer bg-slate-50/60 transition">
        <FileUp class="w-7 h-7 text-indigo-500 mb-2" />
        <span class="text-sm font-medium text-slate-700">
          {{ arquivoAta ? arquivoAta.name : 'Selecione o PDF da ata' }}
        </span>
        <input type="file" accept=".pdf" class="hidden" @change="onFile" />
      </label>

      <p v-if="erro" class="text-xs text-rose-600 font-medium">{{ erro }}</p>

      <div class="flex justify-end">
        <button
          :disabled="!arquivoAta || carregando"
          class="px-4 py-2 rounded-xl text-sm font-medium bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-40 transition"
          @click="gerarResumo"
        >
          {{ carregando ? 'Processando...' : 'Gerar resumo' }}
        </button>
      </div>
    </section>

    <section v-if="resumo" class="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-4">
      <div>
        <h3 class="text-base font-semibold text-slate-800">{{ resumo.titulo_reuniao }}</h3>
        <p v-if="resumo.data_reuniao" class="text-xs text-slate-500">Data: {{ resumo.data_reuniao }}</p>
      </div>
      <p class="text-sm text-slate-700">{{ resumo.resumo_executivo }}</p>

      <div v-if="resumo.participantes?.length">
        <h4 class="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1">Participantes</h4>
        <p class="text-sm text-slate-700">{{ resumo.participantes.join(', ') }}</p>
      </div>

      <div v-if="resumo.decisoes?.length">
        <h4 class="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">Decisões</h4>
        <ul class="list-disc pl-5 space-y-1 text-sm text-slate-700">
          <li v-for="(decisao, index) in resumo.decisoes" :key="index">{{ decisao }}</li>
        </ul>
      </div>

      <div v-if="resumo.encaminhamentos?.length">
        <h4 class="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">Encaminhamentos</h4>
        <ul class="divide-y divide-slate-100">
          <li v-for="(enc, i) in resumo.encaminhamentos" :key="i" class="py-2 text-sm">
            <p class="font-medium text-slate-800">{{ enc.acao }}</p>
            <p class="text-xs text-slate-500">Responsável: {{ enc.responsavel || 'Não definido' }} • Prazo: {{ enc.prazo || 'Não definido' }}</p>
          </li>
        </ul>
      </div>
    </section>
  </div>
</template>
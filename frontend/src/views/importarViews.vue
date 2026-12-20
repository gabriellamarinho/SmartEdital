<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { UploadCloud, RefreshCw, FileText } from 'lucide-vue-next'
import { api } from '@/services/api'
import type { NovoEdital } from '@/types/edital'

const novos = ref<NovoEdital[]>([])
const carregando = ref(false)
const enviando = ref(false)
const arquivoSelecionado = ref<File | null>(null)
const mensagem = ref('')
const tipoMensagem = ref<'ok' | 'erro'>('ok')

async function buscarNovos() {
  carregando.value = true
  try {
    const { data } = await api.get('/editais/novos')
    novos.value = data.novos_editais || []
  } catch {
    tipoMensagem.value = 'erro'
    mensagem.value = 'Não foi possível conectar ao backend (localhost:8000).'
  } finally {
    carregando.value = false
  }
}

function onFileChange(e: Event) {
  const input = e.target as HTMLInputElement
  arquivoSelecionado.value = input.files?.[0] || null
  mensagem.value = ''
}

async function enviarEdital() {
  if (!arquivoSelecionado.value) return
  enviando.value = true
  mensagem.value = ''

  try {
    const formData = new FormData()
    formData.append('arquivo', arquivoSelecionado.value)

    await api.post('/editais/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })

    tipoMensagem.value = 'ok'
    mensagem.value = `Arquivo "${arquivoSelecionado.value.name}" enviado com sucesso!`
    arquivoSelecionado.value = null
    await buscarNovos()
  } catch (err: any) {
    tipoMensagem.value = 'erro'
    mensagem.value = err?.response?.data?.detail || 'Erro ao enviar o PDF (confira se a rota POST /editais/upload existe no backend).'
  } finally {
    enviando.value = false
  }
}

onMounted(buscarNovos)
</script>

<template>
  <div class="space-y-6">
    <section class="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs">
      <h2 class="text-sm font-semibold text-slate-800 mb-1">Enviar novo edital (PDF)</h2>
      <p class="text-xs text-slate-500 mb-4">Arraste ou selecione o arquivo para extração estruturada.</p>

      <label class="flex flex-col items-center justify-center border-2 border-dashed border-slate-200 hover:border-indigo-400 rounded-2xl p-10 cursor-pointer transition bg-slate-50/60">
        <UploadCloud class="w-8 h-8 text-indigo-500 mb-2" />
        <span class="text-sm font-medium text-slate-700">
          {{ arquivoSelecionado ? arquivoSelecionado.name : 'Clique para selecionar um PDF' }}
        </span>
        <span class="text-xs text-slate-400 mt-1">Somente arquivos .pdf</span>
        <input type="file" accept=".pdf" class="hidden" @change="onFileChange" />
      </label>

      <p
        v-if="mensagem"
        class="mt-3 text-xs font-medium"
        :class="tipoMensagem === 'ok' ? 'text-emerald-600' : 'text-rose-600'"
      >
        {{ mensagem }}
      </p>

      <div class="mt-4 flex justify-end">
        <button
          :disabled="!arquivoSelecionado || enviando"
          class="px-4 py-2 rounded-xl text-sm font-medium bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-40 transition"
          @click="enviarEdital"
        >
          {{ enviando ? 'Enviando...' : 'Extrair edital' }}
        </button>
      </div>
    </section>

    <section class="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs">
      <div class="flex items-center justify-between mb-4">
        <div>
          <h2 class="text-sm font-semibold text-slate-800">Editais detectados na pasta</h2>
          <p class="text-xs text-slate-500">Arquivos ainda não processados em inbox_editais.</p>
        </div>
        <button
          class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-100 hover:bg-slate-200 text-slate-700 transition"
          @click="buscarNovos"
        >
          <RefreshCw class="w-3.5 h-3.5" :class="{ 'animate-spin': carregando }" />
          Atualizar
        </button>
      </div>

      <div v-if="novos.length === 0" class="text-sm text-slate-500 py-4">
        Nenhum novo edital pendente na pasta.
      </div>

      <ul v-else class="divide-y divide-slate-100">
        <li v-for="item in novos" :key="item.doc_id" class="py-3 flex items-center justify-between gap-4">
          <div class="flex items-center gap-2.5 min-w-0">
            <FileText class="w-4 h-4 text-indigo-500 shrink-0" />
            <span class="text-sm text-slate-700 truncate">{{ item.arquivo }}</span>
          </div>
          <span class="text-xs text-slate-400 font-mono">{{ item.doc_id }}</span>
        </li>
      </ul>
    </section>
  </div>
</template>
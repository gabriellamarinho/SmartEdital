<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { FileText, Loader2, Play, RefreshCw, UploadCloud } from 'lucide-vue-next'
import { api, mensagemErro, TIMEOUT_LLM } from '@/services/api'
import EditalResultado from '@/common/editalResultado.vue'
import { useEditalStore } from '@/stores/editalStore'
import type { EditalResumo, NovoEdital, ResultadoProcessamento } from '@/types/edital'

const store = useEditalStore()
const novos = ref<NovoEdital[]>([])
const extraidos = ref<EditalResumo[]>([])
const carregando = ref(false)
const processandoPasta = ref(false)
const arquivoSelecionado = ref<File | null>(null)
const erroLista = ref('')
const resultadosPasta = ref<ResultadoProcessamento[]>([])

const textoBotao = computed(() => {
  if (store.etapa === 'enviando') return 'Enviando PDF...'
  if (store.etapa === 'extraindo') return 'Extraindo com o LLM...'
  return 'Extrair edital'
})

async function atualizarListas() {
  carregando.value = true
  erroLista.value = ''
  try {
    const [pendentes, processados] = await Promise.all([
      api.get<{ novos_editais: NovoEdital[] }>('/editais/novos'),
      api.get<EditalResumo[]>('/editais'),
    ])
    novos.value = pendentes.data.novos_editais
    extraidos.value = processados.data
  } catch (error: unknown) {
    erroLista.value = mensagemErro(error, 'Não foi possível listar os editais.')
  } finally {
    carregando.value = false
  }
}

function onFileChange(event: Event) {
  const input = event.target as HTMLInputElement
  arquivoSelecionado.value = input.files?.[0] || null
}

async function extrairEdital() {
  if (!arquivoSelecionado.value || store.ocupado) return
  const sucesso = await store.enviarEExtrair(arquivoSelecionado.value)
  if (sucesso) arquivoSelecionado.value = null
  await atualizarListas()
}

async function extrairDaPasta(item: NovoEdital) {
  if (store.ocupado) return
  await store.usar(item.doc_id, item.arquivo)
  if (store.edital || (await store.extrair())) await atualizarListas()
}

async function extrairTodos() {
  if (processandoPasta.value || store.ocupado) return
  processandoPasta.value = true
  resultadosPasta.value = []
  erroLista.value = ''
  try {
    const timeout = TIMEOUT_LLM * Math.max(1, novos.value.length)
    const { data } = await api.post<{ resultados: ResultadoProcessamento[] }>(
      '/editais/processar-novos',
      null,
      { timeout },
    )
    resultadosPasta.value = data.resultados
    if (store.docId && !store.edital) await store.carregarExtracao()
  } catch (error: unknown) {
    erroLista.value = mensagemErro(error, 'Falha ao processar a pasta.')
  } finally {
    processandoPasta.value = false
    await atualizarListas()
  }
}

async function usarExtraido(item: EditalResumo) {
  await store.usar(item.doc_id, item.arquivo_origem ?? null)
}

watch(() => store.edital, atualizarListas)

onMounted(async () => {
  await store.iniciar()
  await atualizarListas()
})
</script>

<template>
  <div class="space-y-6">
    <section class="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs">
      <h2 class="text-sm font-semibold text-slate-800 mb-1">Enviar novo edital (PDF)</h2>
      <p class="text-xs text-slate-500 mb-4">Envie o arquivo para indexação e extração estruturada.</p>

      <div
        v-if="store.ativo"
        class="mb-4 flex items-center justify-between gap-3 rounded-xl border border-indigo-100 bg-indigo-50/60 px-4 py-3"
      >
        <div class="min-w-0">
          <p class="text-[11px] font-medium text-indigo-700">Edital ativo</p>
          <p class="text-sm text-slate-800 truncate">{{ store.arquivo || 'Edital sem nome' }}</p>
          <p class="text-[10px] font-mono text-slate-400">doc_id: {{ store.docId }}</p>
        </div>
        <button
          class="text-xs font-medium text-slate-500 hover:text-slate-800 disabled:opacity-40"
          :disabled="store.ocupado"
          @click="store.trocar()"
        >
          Trocar
        </button>
      </div>

      <label
        class="flex flex-col items-center justify-center border-2 border-dashed border-slate-200 hover:border-indigo-400 rounded-2xl p-10 cursor-pointer transition bg-slate-50/60"
      >
        <UploadCloud class="w-8 h-8 text-indigo-500 mb-2" />
        <span class="text-sm font-medium text-slate-700">
          {{ arquivoSelecionado ? arquivoSelecionado.name : 'Clique para selecionar um PDF' }}
        </span>
        <span class="text-xs text-slate-400 mt-1">Somente arquivos .pdf</span>
        <input type="file" accept=".pdf" class="hidden" :disabled="store.ocupado" @change="onFileChange" />
      </label>

      <p v-if="store.erro" class="mt-3 text-xs font-medium text-rose-600">{{ store.erro }}</p>
      <p v-else-if="store.etapa === 'extraindo'" class="mt-3 text-xs text-slate-500">
        Indexando o PDF e extraindo os campos. Pode levar alguns minutos, dependendo do provedor LLM.
      </p>

      <div class="mt-4 flex justify-end">
        <button
          :disabled="!arquivoSelecionado || store.ocupado"
          class="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-medium bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-40 transition"
          @click="extrairEdital"
        >
          <Loader2 v-if="store.ocupado" class="w-4 h-4 animate-spin" />
          {{ textoBotao }}
        </button>
      </div>
    </section>

    <section v-if="store.ativo" class="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs">
      <div v-if="store.edital">
        <div class="flex items-center justify-between mb-4">
          <h2 class="text-sm font-semibold text-slate-800">Resumo geral do edital</h2>
          <button
            class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-100 hover:bg-slate-200 text-slate-700 transition disabled:opacity-40"
            :disabled="store.ocupado"
            @click="store.extrair(true)"
          >
            <RefreshCw class="w-3.5 h-3.5" :class="{ 'animate-spin': store.etapa === 'extraindo' }" />
            Extrair novamente
          </button>
        </div>
        <EditalResultado :edital="store.edital" />
        <div class="mt-5 pt-4 border-t border-slate-100 flex flex-wrap gap-2 text-xs font-medium">
          <RouterLink to="/formulario" class="px-3 py-1.5 rounded-lg bg-indigo-50 text-indigo-700 hover:bg-indigo-100">
            Verificar elegibilidade
          </RouterLink>
          <RouterLink to="/perguntas" class="px-3 py-1.5 rounded-lg bg-indigo-50 text-indigo-700 hover:bg-indigo-100">
            Perguntar ao edital
          </RouterLink>
          <RouterLink to="/checkup" class="px-3 py-1.5 rounded-lg bg-indigo-50 text-indigo-700 hover:bg-indigo-100">
            Checkup de documentos
          </RouterLink>
        </div>
      </div>

      <div v-else-if="store.ocupado" class="flex items-center gap-3 text-sm text-slate-600 py-4">
        <Loader2 class="w-4 h-4 animate-spin text-indigo-500" />
        Extraindo os dados do edital...
      </div>

      <div v-else class="flex items-center justify-between gap-4">
        <div>
          <h2 class="text-sm font-semibold text-slate-800">Este edital ainda não foi extraído</h2>
          <p class="text-xs text-slate-500">O PDF já está disponível; falta executar a extração.</p>
          <p v-if="store.erro" class="mt-2 text-xs text-rose-600">{{ store.erro }}</p>
        </div>
        <button
          class="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-sm font-medium bg-indigo-600 text-white hover:bg-indigo-700 transition"
          :disabled="store.ocupado"
          @click="store.extrair()"
        >
          <Play class="w-4 h-4" />
          Extrair agora
        </button>
      </div>
    </section>

    <section class="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs">
      <div class="flex items-center justify-between mb-4 gap-3">
        <div>
          <h2 class="text-sm font-semibold text-slate-800">Editais detectados na pasta</h2>
          <p class="text-xs text-slate-500">Arquivos ainda sem uma extração válida em inbox_editais.</p>
        </div>
        <div class="flex gap-2">
          <button
            v-if="novos.length"
            class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-indigo-600 hover:bg-indigo-700 text-white transition disabled:opacity-40"
            :disabled="processandoPasta || store.ocupado"
            @click="extrairTodos"
          >
            <Loader2 v-if="processandoPasta" class="w-3.5 h-3.5 animate-spin" />
            Extrair todos
          </button>
          <button
            class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-100 hover:bg-slate-200 text-slate-700 transition"
            :disabled="carregando"
            @click="atualizarListas"
          >
            <RefreshCw class="w-3.5 h-3.5" :class="{ 'animate-spin': carregando }" />
            Atualizar
          </button>
        </div>
      </div>

      <p v-if="erroLista" class="text-xs font-medium text-rose-600 mb-3">{{ erroLista }}</p>

      <ul v-if="resultadosPasta.length" class="mb-4 space-y-1 text-xs">
        <li
          v-for="resultado in resultadosPasta"
          :key="resultado.doc_id"
          :class="resultado.status === 'ok' ? 'text-emerald-600' : 'text-rose-600'"
        >
          {{ resultado.arquivo }} —
          {{
            resultado.status === 'ok'
              ? `extraído: ${resultado.titulo}`
              : resultado.status === 'nao_processado'
                ? 'não processado (falha do provedor anterior)'
                : resultado.erro
          }}
        </li>
      </ul>

      <div v-if="novos.length === 0" class="text-sm text-slate-500 py-4">
        Nenhum novo edital pendente na pasta.
      </div>
      <ul v-else class="divide-y divide-slate-100">
        <li v-for="item in novos" :key="item.doc_id" class="py-3 flex items-center justify-between gap-4">
          <div class="flex items-center gap-2.5 min-w-0">
            <FileText class="w-4 h-4 text-indigo-500 shrink-0" />
            <span class="text-sm text-slate-700 truncate">{{ item.arquivo }}</span>
          </div>
          <div class="flex items-center gap-3 shrink-0">
            <span class="hidden sm:inline text-xs text-slate-400 font-mono">{{ item.doc_id }}</span>
            <button
              class="px-2.5 py-1 rounded-lg text-xs font-medium bg-indigo-50 text-indigo-700 hover:bg-indigo-100 disabled:opacity-40"
              :disabled="store.ocupado || processandoPasta"
              @click="extrairDaPasta(item)"
            >
              Extrair
            </button>
          </div>
        </li>
      </ul>
    </section>

    <section v-if="extraidos.length" class="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs">
      <h2 class="text-sm font-semibold text-slate-800 mb-1">Editais já extraídos</h2>
      <p class="text-xs text-slate-500 mb-3">Escolha qual edital as outras abas devem usar.</p>
      <ul class="divide-y divide-slate-100">
        <li v-for="item in extraidos" :key="item.doc_id" class="py-3 flex items-center justify-between gap-4">
          <div class="min-w-0">
            <p class="text-sm text-slate-800 truncate">{{ item.titulo }}</p>
            <p class="text-xs text-slate-500 truncate">
              {{ item.orgao_responsavel }}<span v-if="item.arquivo_origem"> · {{ item.arquivo_origem }}</span>
            </p>
          </div>
          <span v-if="item.doc_id === store.docId" class="text-xs font-medium text-emerald-600 shrink-0">Ativo</span>
          <button
            v-else
            class="px-2.5 py-1 rounded-lg text-xs font-medium bg-slate-100 text-slate-700 hover:bg-slate-200 shrink-0"
            @click="usarExtraido(item)"
          >
            Usar
          </button>
        </li>
      </ul>
    </section>
  </div>
</template>

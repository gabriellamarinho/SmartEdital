<script setup lang="ts">
import { nextTick, onMounted, ref } from 'vue'
import { Send } from 'lucide-vue-next'
import { api, mensagemErro, TIMEOUT_LLM } from '@/services/api'
import { useEditalStore } from '@/stores/editalStore'
import AvisoEdital from '@/common/avisoEdital.vue'
import type { FonteResposta } from '@/types/edital'

interface Mensagem {
  papel: 'user' | 'assistant'
  texto: string
  fontes?: FonteResposta[]
  erro?: boolean
}

const store = useEditalStore()
const pergunta = ref('')
const enviando = ref(false)
const mensagens = ref<Mensagem[]>([])
const lista = ref<HTMLElement | null>(null)

async function rolarParaOFim() {
  await nextTick()
  lista.value?.scrollTo({ top: lista.value.scrollHeight, behavior: 'smooth' })
}

function paginas(fontes: FonteResposta[]) {
  return [...new Set(fontes.map((fonte) => fonte.pagina).filter((pagina) => pagina != null))].join(', ')
}

async function enviar() {
  const texto = pergunta.value.trim()
  const docId = store.docId
  if (!texto || enviando.value || !docId) return

  const historico = mensagens.value
    .filter((mensagem) => !mensagem.erro)
    .map((mensagem) => ({ role: mensagem.papel, content: mensagem.texto }))

  mensagens.value.push({ papel: 'user', texto })
  pergunta.value = ''
  enviando.value = true
  void rolarParaOFim()

  try {
    const { data } = await api.post<{ resposta: string; fontes: FonteResposta[] }>(
      `/editais/${encodeURIComponent(docId)}/perguntar`,
      { pergunta: texto, historico },
      { timeout: TIMEOUT_LLM },
    )
    mensagens.value.push({ papel: 'assistant', texto: data.resposta, fontes: data.fontes })
  } catch (error: unknown) {
    mensagens.value.push({
      papel: 'assistant',
      texto: mensagemErro(error, 'Não foi possível obter a resposta.'),
      erro: true,
    })
  } finally {
    enviando.value = false
    void rolarParaOFim()
  }
}

onMounted(() => store.iniciar())
</script>

<template>
  <AvisoEdital v-if="!store.ativo" />

  <div v-else class="bg-white border border-slate-200 rounded-2xl shadow-xs flex flex-col h-[70vh]">
    <div class="px-5 py-3 border-b border-slate-100 text-xs text-slate-500 truncate">
      Perguntando sobre:
      <span class="font-medium text-slate-700">{{ store.edital?.titulo || store.arquivo }}</span>
    </div>

    <div ref="lista" class="flex-1 p-5 space-y-3 overflow-y-auto">
      <div class="flex justify-start">
        <div class="max-w-[80%] px-4 py-2.5 rounded-2xl text-sm leading-relaxed bg-slate-100 text-slate-800">
          Faça uma pergunta sobre o edital selecionado.
        </div>
      </div>

      <div
        v-for="(mensagem, index) in mensagens"
        :key="index"
        class="flex"
        :class="mensagem.papel === 'user' ? 'justify-end' : 'justify-start'"
      >
        <div
          class="max-w-[80%] px-4 py-2.5 rounded-2xl text-sm leading-relaxed whitespace-pre-wrap"
          :class="
            mensagem.papel === 'user'
              ? 'bg-indigo-600 text-white'
              : mensagem.erro
                ? 'bg-rose-50 text-rose-700'
                : 'bg-slate-100 text-slate-800'
          "
        >
          {{ mensagem.texto }}
          <details v-if="mensagem.fontes?.length" class="mt-2 text-xs text-slate-500">
            <summary class="cursor-pointer select-none">Fontes (p. {{ paginas(mensagem.fontes) }})</summary>
            <div
              v-for="(fonte, fonteIndex) in mensagem.fontes.slice(0, 3)"
              :key="fonteIndex"
              class="mt-1.5 border-l-2 border-slate-300 pl-2"
            >
              <span class="font-medium">
                p. {{ fonte.pagina ?? '?' }} · {{ Math.round(fonte.similaridade * 100) }}%
              </span>
              <p class="line-clamp-3">{{ fonte.trecho }}</p>
            </div>
          </details>
        </div>
      </div>

      <div v-if="enviando" class="flex justify-start">
        <div class="px-4 py-2.5 rounded-2xl text-sm bg-slate-100 text-slate-400">
          Consultando o edital...
        </div>
      </div>
    </div>

    <form class="p-3 border-t border-slate-100 flex gap-2" @submit.prevent="enviar">
      <input
        v-model="pergunta"
        placeholder="Ex.: Qual o prazo final de inscrição?"
        class="flex-1 border border-slate-200 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-200"
      />
      <button
        type="submit"
        :disabled="enviando || !pergunta.trim()"
        class="px-4 py-2.5 rounded-xl bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-40 transition inline-flex items-center gap-1.5 text-sm font-medium"
      >
        <Send class="w-4 h-4" />
        {{ enviando ? '...' : 'Enviar' }}
      </button>
    </form>
  </div>
</template>

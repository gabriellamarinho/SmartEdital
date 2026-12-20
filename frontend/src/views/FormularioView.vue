<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { api, mensagemErro, TIMEOUT_LLM } from '@/services/api'
import { useEditalStore } from '@/stores/editalStore'
import AvisoEdital from '@/common/avisoEdital.vue'
import type { PerfilUsuario, RespostaRequisito, ResultadoElegibilidade } from '@/types/edital'

const store = useEditalStore()
const usarPerfil = ref(false)
const carregando = ref(false)
const erro = ref('')
const erroPerfil = ref('')
const resultado = ref<ResultadoElegibilidade | null>(null)
const respostas = ref<RespostaRequisito[]>([])

const perfil = ref<PerfilUsuario>({
  nome: '',
  cidade: '',
  estado: '',
  escolaridade: '',
  area_atuacao: '',
  resumo_livre: '',
})

function montarRespostas() {
  respostas.value = (store.edital?.requisitos_elegibilidade ?? []).map((requisito) => ({
    requisito,
    situacao: 'NAO_SEI',
    observacao: '',
  }))
  resultado.value = null
}

async function carregarPerfil() {
  try {
    const { data } = await api.get<PerfilUsuario>('/perfil')
    perfil.value = { ...perfil.value, ...data }
    usarPerfil.value = Object.values(data).some((value) => typeof value === 'string' && value.trim() !== '')
  } catch (error: unknown) {
    erroPerfil.value = mensagemErro(error, 'Não foi possível carregar o perfil salvo.')
  }
}

async function analisarElegibilidade() {
  if (!store.docId || !respostas.value.length || carregando.value) return

  carregando.value = true
  erro.value = ''
  erroPerfil.value = ''
  resultado.value = null

  try {
    const { data } = await api.post<ResultadoElegibilidade>(
      '/elegibilidade',
      {
        doc_id: store.docId,
        respostas: respostas.value,
        perfil_opcional: usarPerfil.value ? perfil.value : null,
      },
      { timeout: TIMEOUT_LLM },
    )
    resultado.value = data
    if (usarPerfil.value) {
      try {
        await api.put('/perfil', perfil.value)
      } catch (error: unknown) {
        erroPerfil.value = mensagemErro(error, 'Resultado criado, mas não foi possível salvar o perfil.')
      }
    }
  } catch (error: unknown) {
    erro.value = mensagemErro(error, 'Erro ao analisar elegibilidade.')
  } finally {
    carregando.value = false
  }
}

function corStatus(status: ResultadoElegibilidade['status']) {
  if (status === 'ELEGIVEL') return 'bg-emerald-50 text-emerald-700'
  if (status === 'INELEGIVEL') return 'bg-rose-50 text-rose-700'
  return 'bg-amber-50 text-amber-700'
}

watch(() => store.edital?.doc_id, montarRespostas, { immediate: true })

onMounted(async () => {
  await store.iniciar()
  await carregarPerfil()
})
</script>

<template>
  <AvisoEdital v-if="!store.edital" />

  <div v-else class="space-y-6">
    <section class="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs">
      <div class="flex items-center justify-between">
        <div>
          <h2 class="text-sm font-semibold text-slate-800">Minhas informações (opcional)</h2>
          <p class="text-xs text-slate-500">Use seus dados para esclarecer requisitos em aberto.</p>
        </div>
        <label class="inline-flex items-center gap-2 cursor-pointer text-xs font-medium text-slate-700">
          <input v-model="usarPerfil" type="checkbox" class="rounded accent-indigo-600" />
          Ativar
        </label>
      </div>

      <p v-if="erroPerfil" class="mt-3 text-xs text-rose-600">{{ erroPerfil }}</p>
      <div v-if="usarPerfil" class="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4 pt-4 border-t border-slate-100">
        <input v-model="perfil.nome" placeholder="Nome" class="border border-slate-200 rounded-xl px-3 py-2 text-sm" />
        <input v-model="perfil.escolaridade" placeholder="Escolaridade" class="border border-slate-200 rounded-xl px-3 py-2 text-sm" />
        <input v-model="perfil.cidade" placeholder="Cidade" class="border border-slate-200 rounded-xl px-3 py-2 text-sm" />
        <input v-model="perfil.estado" placeholder="Estado" class="border border-slate-200 rounded-xl px-3 py-2 text-sm" />
        <input v-model="perfil.area_atuacao" placeholder="Área de atuação" class="md:col-span-2 border border-slate-200 rounded-xl px-3 py-2 text-sm" />
        <textarea
          v-model="perfil.resumo_livre"
          rows="3"
          placeholder="Outras informações relevantes (certificações, experiência, vínculos...)"
          class="md:col-span-2 border border-slate-200 rounded-xl px-3 py-2 text-sm"
        />
      </div>
    </section>

    <section class="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-4">
      <div>
        <h2 class="text-sm font-semibold text-slate-800">Requisitos do edital</h2>
        <p class="text-xs text-slate-500">
          {{ store.edital.titulo }} — indique o que você já cumpre para gerar o diagnóstico.
        </p>
      </div>

      <p v-if="respostas.length === 0" class="text-sm text-slate-500">
        A extração não encontrou requisitos neste edital. Use “Extrair novamente” na aba Importar.
      </p>

      <div
        v-for="(item, idx) in respostas"
        :key="idx"
        class="p-4 rounded-xl bg-slate-50 border border-slate-100 space-y-2"
      >
        <p class="text-sm font-medium text-slate-700">{{ item.requisito }}</p>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-2">
          <select v-model="item.situacao" class="border border-slate-200 bg-white rounded-lg px-3 py-2 text-sm">
            <option value="ATENDIDO">Atendido</option>
            <option value="PARCIAL">Parcial</option>
            <option value="NAO_ATENDIDO">Não atendido</option>
            <option value="NAO_SEI">Não sei</option>
          </select>
          <input
            v-model="item.observacao"
            placeholder="Observação rápida (opcional)"
            class="md:col-span-2 border border-slate-200 bg-white rounded-lg px-3 py-2 text-sm"
          />
        </div>
      </div>

      <p v-if="erro" class="text-xs text-rose-600 font-medium">{{ erro }}</p>
      <div class="flex justify-end">
        <button
          :disabled="carregando || !respostas.length"
          class="px-4 py-2 rounded-xl text-sm font-medium bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-40 transition"
          @click="analisarElegibilidade"
        >
          {{ carregando ? 'Analisando...' : 'Analisar elegibilidade' }}
        </button>
      </div>
    </section>

    <section v-if="resultado" class="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-4">
      <div class="flex items-center justify-between gap-3">
        <h3 class="text-sm font-semibold text-slate-800">
          Resultado:
          <span class="ml-1 text-xs font-semibold px-2.5 py-1 rounded-full" :class="corStatus(resultado.status)">
            {{ resultado.status }}
          </span>
        </h3>
        <span class="text-xs font-semibold text-indigo-700 bg-indigo-50 px-2.5 py-1 rounded-full">
          Aderência: {{ resultado.score_aderencia }}%
        </span>
      </div>
      <p class="text-sm text-slate-700">{{ resultado.justificativa }}</p>

      <div
        v-for="bloco in [
          { titulo: 'Critérios atendidos', itens: resultado.criterios_atendidos },
          { titulo: 'Pendências ou riscos', itens: resultado.pendencias_ou_riscos },
          { titulo: 'Próximos passos', itens: resultado.proximos_passos },
        ]"
        :key="bloco.titulo"
      >
        <template v-if="bloco.itens.length">
          <h4 class="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1">{{ bloco.titulo }}</h4>
          <ul class="list-disc pl-5 space-y-1 text-sm text-slate-700">
            <li v-for="(item, index) in bloco.itens" :key="index">{{ item }}</li>
          </ul>
        </template>
      </div>
    </section>
  </div>
</template>

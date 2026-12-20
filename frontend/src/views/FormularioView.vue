<script setup lang="ts">
import { ref } from 'vue'
import { api } from '@/services/api'
import type { PerfilUsuario, RespostaRequisito, ResultadoElegibilidade } from '@/types/edital'

const usarPerfil = ref(false)
const carregando = ref(false)
const erro = ref('')
const resultado = ref<ResultadoElegibilidade | null>(null)

const perfil = ref<PerfilUsuario>({
  nome: '',
  cidade: '',
  estado: '',
  escolaridade: '',
  area_atuacao: '',
  resumo_livre: '',
})

const respostas = ref<RespostaRequisito[]>([
  { requisito: 'Ensino superior completo ou em andamento', situacao: 'ATENDIDO', observacao: '' },
  { requisito: 'Residir no Brasil', situacao: 'ATENDIDO', observacao: '' },
])

async function analisarElegibilidade() {
  carregando.value = true
  erro.value = ''
  resultado.value = null

  try {
    const { data } = await api.post<ResultadoElegibilidade>('/editais/elegibilidade', {
      doc_id: 'demo',
      respostas: respostas.value,
      perfil_opcional: usarPerfil.value ? perfil.value : null,
    })
    resultado.value = data
  } catch (err: any) {
    erro.value = err?.response?.data?.detail || 'Erro ao analisar elegibilidade no backend.'
  } finally {
    carregando.value = false
  }
}
</script>

<template>
  <div class="space-y-6">
    <section class="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs">
      <div class="flex items-center justify-between">
        <div>
          <h2 class="text-sm font-semibold text-slate-800">Minhas informações (opcional)</h2>
          <p class="text-xs text-slate-500">Use seus dados para ajudar o agente a avaliar requisitos em aberto.</p>
        </div>
        <label class="inline-flex items-center gap-2 cursor-pointer text-xs font-medium text-slate-700">
          <input v-model="usarPerfil" type="checkbox" class="rounded accent-indigo-600" />
          Ativar
        </label>
      </div>

      <div v-if="usarPerfil" class="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4 pt-4 border-t border-slate-100">
        <input v-model="perfil.nome" placeholder="Nome" class="border border-slate-200 rounded-xl px-3 py-2 text-sm" />
        <input v-model="perfil.escolaridade" placeholder="Escolaridade" class="border border-slate-200 rounded-xl px-3 py-2 text-sm" />
        <input v-model="perfil.cidade" placeholder="Cidade" class="border border-slate-200 rounded-xl px-3 py-2 text-sm" />
        <input v-model="perfil.area_atuacao" placeholder="Área de atuação" class="border border-slate-200 rounded-xl px-3 py-2 text-sm" />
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
        <p class="text-xs text-slate-500">Indique o que você já cumpre para gerar o diagnóstico de elegibilidade.</p>
      </div>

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
          :disabled="carregando"
          class="px-4 py-2 rounded-xl text-sm font-medium bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-40 transition"
          @click="analisarElegibilidade"
        >
          {{ carregando ? 'Analisando...' : 'Analisar elegibilidade' }}
        </button>
      </div>
    </section>

    <section v-if="resultado" class="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-3">
      <div class="flex items-center justify-between">
        <h3 class="text-sm font-semibold text-slate-800">Resultado: {{ resultado.status }}</h3>
        <span class="text-xs font-semibold text-indigo-700 bg-indigo-50 px-2.5 py-1 rounded-full">
          Aderência: {{ resultado.score_aderencia }}%
        </span>
      </div>
      <p class="text-sm text-slate-700">{{ resultado.justificativa }}</p>
    </section>
  </div>
</template>
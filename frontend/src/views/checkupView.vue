<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { CheckSquare, FileText, Plus, Printer, RefreshCw, Save, Trash2, Upload } from 'lucide-vue-next'
import { api, mensagemErro, TIMEOUT_LLM } from '@/services/api'
import { useEditalStore } from '@/stores/editalStore'
import AvisoEdital from '@/common/avisoEdital.vue'
import type { CheckupDocumentos, ItemChecklist } from '@/types/edital'

const store = useEditalStore()
const checklist = ref<CheckupDocumentos | null>(null)
const carregando = ref(false)
const salvando = ref(false)
const enviandoId = ref<string | null>(null)
const erro = ref('')
const sucesso = ref('')
const novoItem = ref('')

const aplicaveis = computed(() => checklist.value?.itens.filter((item) => item.status !== 'NAO_SE_APLICA') ?? [])
const prontos = computed(() =>
  aplicaveis.value.filter((item) => item.status === 'TENHO' || item.status === 'VALIDADO').length,
)
const progresso = computed(() =>
  aplicaveis.value.length ? Math.round((prontos.value / aplicaveis.value.length) * 100) : 0,
)

function badgeClass(status: ItemChecklist['status']) {
  if (status === 'VALIDADO' || status === 'TENHO') return 'bg-emerald-50 text-emerald-700'
  if (status === 'INCONSISTENTE') return 'bg-rose-50 text-rose-700'
  if (status === 'ENVIADO') return 'bg-sky-50 text-sky-700'
  return 'bg-amber-50 text-amber-700'
}

async function carregarChecklist(refazer = false) {
  const docId = store.docId
  if (!docId || !store.edital) {
    checklist.value = null
    return
  }

  carregando.value = true
  erro.value = ''
  sucesso.value = ''
  try {
    const { data } = await api.post<CheckupDocumentos>(
      '/checkup/gerar',
      { doc_id: docId },
      { params: { refazer } },
    )
    if (store.docId === docId) checklist.value = data
  } catch (error: unknown) {
    if (store.docId === docId) erro.value = mensagemErro(error, 'Não foi possível gerar o checklist.')
  } finally {
    if (store.docId === docId) carregando.value = false
  }
}

async function enviarDocumento(item: ItemChecklist, event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  const docId = store.docId
  if (!file || !docId || enviandoId.value) return

  enviandoId.value = item.id
  erro.value = ''
  sucesso.value = ''
  try {
    const formData = new FormData()
    formData.append('arquivo', file)
    const { data } = await api.post<ItemChecklist>(
      `/checkup/${encodeURIComponent(docId)}/${encodeURIComponent(item.id)}/upload`,
      formData,
      { timeout: TIMEOUT_LLM },
    )
    Object.assign(item, data)
    sucesso.value = 'Documento enviado e conferido.'
  } catch (error: unknown) {
    erro.value = mensagemErro(error, `Erro ao enviar "${file.name}".`)
  } finally {
    enviandoId.value = null
    input.value = ''
  }
}

async function salvarChecklist() {
  const docId = store.docId
  if (!docId || !checklist.value || salvando.value || carregando.value) return

  salvando.value = true
  erro.value = ''
  sucesso.value = ''
  try {
    await api.put(`/checkup/${encodeURIComponent(docId)}`, checklist.value)
    sucesso.value = 'Checklist salvo.'
  } catch (error: unknown) {
    erro.value = mensagemErro(error, 'Não foi possível salvar o checklist.')
  } finally {
    salvando.value = false
  }
}

function adicionarItem() {
  const nome = novoItem.value.trim()
  if (!nome || !checklist.value) return
  checklist.value.itens.push({
    id: crypto.randomUUID(),
    nome_documento: nome,
    obrigatorio: false,
    status: 'PENDENTE',
    arquivo_enviado: null,
    observacao_validacao: null,
  })
  novoItem.value = ''
}

function removerItem(id: string) {
  if (checklist.value) checklist.value.itens = checklist.value.itens.filter((item) => item.id !== id)
}

async function exportarPdf() {
  const docId = store.docId
  if (!docId) return

  erro.value = ''
  try {
    const { data } = await api.get<Blob>(`/checkup/${encodeURIComponent(docId)}/pdf`, {
      responseType: 'blob',
    })
    const url = URL.createObjectURL(data)
    const link = document.createElement('a')
    link.href = url
    link.download = `checklist_${docId}.pdf`
    link.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  } catch (error: unknown) {
    erro.value = mensagemErro(error, 'Não foi possível exportar o PDF.')
  }
}

watch(
  () => store.edital?.doc_id,
  () => {
    checklist.value = null
    void carregarChecklist()
  },
)

onMounted(async () => {
  await store.iniciar()
  if (!checklist.value && !carregando.value) await carregarChecklist()
})
</script>

<template>
  <AvisoEdital v-if="!store.edital" />

  <section v-else class="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-5">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 class="text-sm font-semibold text-slate-800 flex items-center gap-2">
          <CheckSquare class="w-4 h-4 text-indigo-600" />
          Checkup de documentos
        </h2>
        <p class="text-xs text-slate-500">
          Marque o que você possui ou envie o PDF de cada item para conferência automática.
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2 print:hidden">
        <button
          class="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-200 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40 transition"
          :disabled="carregando"
          @click="carregarChecklist()"
        >
          <RefreshCw class="w-3.5 h-3.5" :class="{ 'animate-spin': carregando }" />
          Atualizar
        </button>
        <button
          class="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-200 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40 transition"
          :disabled="!checklist"
          @click="exportarPdf"
        >
          <Printer class="w-3.5 h-3.5" />
          Exportar PDF
        </button>
        <button
          class="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-indigo-600 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-40 transition"
          :disabled="!checklist || salvando || carregando"
          @click="salvarChecklist"
        >
          <Save class="w-3.5 h-3.5" />
          {{ salvando ? 'Salvando...' : 'Salvar checklist' }}
        </button>
      </div>
    </div>

    <div class="flex items-center gap-2 rounded-xl bg-indigo-50/70 border border-indigo-100 px-3.5 py-2 text-xs text-slate-700">
      <FileText class="w-4 h-4 text-indigo-500 shrink-0" />
      <span class="truncate">
        Checklist vinculado a: <strong>{{ store.arquivo || store.edital.titulo }}</strong>
      </span>
    </div>

    <p v-if="erro" class="text-xs text-rose-600 font-medium">{{ erro }}</p>
    <p v-if="sucesso" class="text-xs text-emerald-600 font-medium">{{ sucesso }}</p>

    <div v-if="checklist?.itens.length" class="space-y-1.5">
      <div class="flex justify-between text-xs text-slate-600">
        <span>{{ prontos }} de {{ aplicaveis.length }} prontos</span>
        <span class="font-semibold text-indigo-700">{{ progresso }}%</span>
      </div>
      <div class="h-2 rounded-full bg-slate-100 overflow-hidden">
        <div class="h-full bg-indigo-600 transition-all duration-300" :style="{ width: `${progresso}%` }" />
      </div>
    </div>

    <p v-if="checklist && checklist.itens.length === 0" class="text-sm text-slate-500">
      A extração não encontrou documentos exigidos. Você pode adicionar itens manualmente abaixo.
    </p>

    <div v-if="checklist?.itens.length" class="divide-y divide-slate-100">
      <div
        v-for="item in checklist.itens"
        :key="item.id"
        class="py-4 grid grid-cols-1 md:grid-cols-12 gap-3 items-center"
      >
        <div class="md:col-span-4 min-w-0">
          <p class="text-sm font-medium text-slate-800">
            {{ item.nome_documento }}
            <span v-if="item.obrigatorio" class="ml-1 text-[10px] text-rose-600 font-semibold">*</span>
          </p>
          <span class="inline-block mt-1 text-[11px] font-medium px-2.5 py-0.5 rounded-full" :class="badgeClass(item.status)">
            {{ item.status }}
          </span>
          <p v-if="item.arquivo_enviado" class="text-[11px] text-slate-400 truncate">{{ item.arquivo_enviado }}</p>
        </div>

        <div class="md:col-span-3">
          <select
            v-model="item.status"
            class="w-full border border-slate-200 bg-white rounded-lg px-2.5 py-1.5 text-xs font-medium text-slate-700"
          >
            <option value="PENDENTE">Pendente</option>
            <option value="TENHO">Já tenho</option>
            <option value="PROVIDENCIANDO">Providenciando</option>
            <option value="NAO_SE_APLICA">Não se aplica</option>
            <option value="ENVIADO">Enviado para validação</option>
            <option value="VALIDADO">Validado</option>
            <option value="INCONSISTENTE">Inconsistente</option>
          </select>
        </div>

        <div class="md:col-span-3">
          <input
            v-model="item.observacao_validacao"
            placeholder="Observação..."
            class="w-full border border-slate-200 rounded-lg px-2.5 py-1.5 text-xs"
          />
        </div>

        <div class="md:col-span-2 flex items-center justify-end gap-2 print:hidden">
          <label class="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-indigo-50 text-xs font-medium text-indigo-700 hover:bg-indigo-100 cursor-pointer">
            <Upload class="w-3.5 h-3.5" />
            {{ enviandoId === item.id ? 'Enviando...' : 'Enviar PDF' }}
            <input
              type="file"
              accept=".pdf,application/pdf"
              class="hidden"
              :disabled="Boolean(enviandoId)"
              @change="enviarDocumento(item, $event)"
            />
          </label>
          <button
            class="p-1.5 text-slate-400 hover:text-rose-600 rounded-lg transition"
            title="Remover"
            @click="removerItem(item.id)"
          >
            <Trash2 class="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>

    <form class="flex gap-2 pt-2 print:hidden" @submit.prevent="adicionarItem">
      <input
        v-model="novoItem"
        placeholder="Adicionar documento extra..."
        class="flex-1 border border-slate-200 rounded-xl px-3 py-2 text-sm"
      />
      <button
        type="submit"
        class="inline-flex items-center gap-1 px-3.5 py-2 rounded-xl bg-slate-900 text-white text-xs font-medium hover:bg-slate-800 transition"
      >
        <Plus class="w-3.5 h-3.5" />
        Adicionar
      </button>
    </form>
  </section>
</template>

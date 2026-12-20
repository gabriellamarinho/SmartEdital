import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import axios from 'axios'
import { api, mensagemErro, TIMEOUT_LLM } from '@/services/api'
import type { EditalExtraido } from '@/types/edital'

const STORAGE_KEY = 'smartedital:edital-ativo'

type Etapa = 'ocioso' | 'enviando' | 'extraindo'

export const useEditalStore = defineStore('edital', () => {
  const docId = ref<string | null>(null)
  const arquivo = ref<string | null>(null)
  const edital = ref<EditalExtraido | null>(null)
  const etapa = ref<Etapa>('ocioso')
  const erro = ref('')
  let iniciado = false

  const ativo = computed(() => docId.value !== null)
  const ocupado = computed(() => etapa.value !== 'ocioso')

  function salvarLocal() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify({ docId: docId.value, arquivo: arquivo.value }))
    } catch {
      // O edital continua utilizável durante a sessão mesmo se o storage estiver indisponível.
    }
  }

  function definirAtivo(id: string, nomeArquivo: string | null, extraido: EditalExtraido | null = null) {
    docId.value = id
    arquivo.value = nomeArquivo
    edital.value = extraido
    erro.value = ''
    salvarLocal()
  }

  async function carregarExtracao() {
    const id = docId.value
    if (!id) return

    try {
      const { data } = await api.get<EditalExtraido>(`/editais/${encodeURIComponent(id)}`)
      if (docId.value !== id) return
      edital.value = data
      arquivo.value = data.arquivo_origem || arquivo.value
    } catch (error: unknown) {
      if (docId.value !== id) return
      if (axios.isAxiosError(error) && error.response?.status === 404) {
        edital.value = null
      } else {
        erro.value = mensagemErro(error, 'Não foi possível carregar o edital.')
      }
    }
  }

  async function iniciar() {
    if (iniciado) return
    iniciado = true
    try {
      const salvo = JSON.parse(localStorage.getItem(STORAGE_KEY) || 'null')
      if (typeof salvo?.docId === 'string' && salvo.docId) {
        docId.value = salvo.docId
        arquivo.value = typeof salvo.arquivo === 'string' ? salvo.arquivo : null
      }
    } catch {
      // Um valor corrompido não impede o usuário de selecionar outro edital.
    }
    await carregarExtracao()
  }

  async function extrair(forcar = false): Promise<boolean> {
    const id = docId.value
    if (!id) return false

    etapa.value = 'extraindo'
    erro.value = ''
    try {
      const { data } = await api.post<EditalExtraido>(
        `/editais/${encodeURIComponent(id)}/extrair`,
        null,
        { params: { forcar }, timeout: TIMEOUT_LLM },
      )
      if (docId.value !== id) return false
      edital.value = data
      arquivo.value = data.arquivo_origem || arquivo.value
      salvarLocal()
      return true
    } catch (error: unknown) {
      if (docId.value === id) erro.value = mensagemErro(error, 'Falha ao extrair o edital.')
      return false
    } finally {
      etapa.value = 'ocioso'
    }
  }

  async function enviarEExtrair(file: File): Promise<boolean> {
    etapa.value = 'enviando'
    erro.value = ''
    try {
      const form = new FormData()
      form.append('arquivo', file)
      const { data } = await api.post<{ doc_id: string; arquivo: string }>('/editais/upload', form)
      definirAtivo(data.doc_id, data.arquivo)
    } catch (error: unknown) {
      erro.value = mensagemErro(error, 'Erro ao enviar o PDF.')
      etapa.value = 'ocioso'
      return false
    }
    return extrair()
  }

  async function usar(id: string, nomeArquivo: string | null) {
    definirAtivo(id, nomeArquivo)
    await carregarExtracao()
  }

  function trocar() {
    docId.value = null
    arquivo.value = null
    edital.value = null
    erro.value = ''
    salvarLocal()
  }

  return {
    docId,
    arquivo,
    edital,
    etapa,
    erro,
    ativo,
    ocupado,
    iniciar,
    extrair,
    enviarEExtrair,
    usar,
    trocar,
    carregarExtracao,
  }
})

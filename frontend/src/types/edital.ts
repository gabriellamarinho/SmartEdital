export interface NovoEdital {
  doc_id: string
  arquivo: string
  caminho: string
}

export interface EditalResumo {
  doc_id: string
  titulo: string
  orgao_responsavel: string
  arquivo_origem?: string | null
}

export interface ResultadoProcessamento {
  doc_id: string
  arquivo: string
  status: 'ok' | 'erro' | 'nao_processado'
  titulo?: string
  erro?: string
}

export interface FonteResposta {
  pagina?: number | null
  similaridade: number
  trecho: string
}

export interface DataImportante {
  evento: string
  data: string
  observacao?: string | null
}

export interface EditalExtraido {
  doc_id?: string | null
  arquivo_origem?: string | null
  titulo: string
  orgao_responsavel: string
  resumo: string
  datas_importantes: DataImportante[]
  requisitos_elegibilidade: string[]
  documentos_exigidos: string[]
  valor_bolsa_ou_beneficio?: string | null
  link_inscricao?: string | null
  numero_edital?: string | null
  publico_alvo?: string | null
  vagas?: string | null
  criterios_selecao?: string[]
  como_se_inscrever?: string | null
  recursos_e_contato?: string | null
}

export type SituacaoRequisito = 'ATENDIDO' | 'PARCIAL' | 'NAO_ATENDIDO' | 'NAO_SEI'

export interface RespostaRequisito {
  requisito: string
  situacao: SituacaoRequisito
  observacao?: string
}

export interface PerfilUsuario {
  nome?: string | null
  cidade?: string | null
  estado?: string | null
  escolaridade?: string | null
  area_atuacao?: string | null
  resumo_livre?: string | null
}

export interface ResultadoElegibilidade {
  status: 'ELEGIVEL' | 'PARCIAL' | 'INELEGIVEL'
  score_aderencia: number
  criterios_atendidos: string[]
  pendencias_ou_riscos: string[]
  proximos_passos: string[]
  justificativa: string
}

export interface ItemChecklist {
  id: string
  nome_documento: string
  obrigatorio: boolean
  status:
    | 'PENDENTE'
    | 'TENHO'
    | 'PROVIDENCIANDO'
    | 'NAO_SE_APLICA'
    | 'ENVIADO'
    | 'VALIDADO'
    | 'INCONSISTENTE'
  arquivo_enviado?: string | null
  observacao_validacao?: string | null
}

export interface CheckupDocumentos {
  doc_id: string
  titulo_edital: string
  itens: ItemChecklist[]
}

export interface Encaminhamento {
  acao: string
  responsavel?: string | null
  prazo?: string | null
  status: string
}

export interface AtaResumida {
  titulo_reuniao: string
  data_reuniao?: string | null
  participantes: string[]
  resumo_executivo: string
  decisoes: string[]
  encaminhamentos: Encaminhamento[]
}
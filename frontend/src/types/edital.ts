export interface NovoEdital {
  doc_id: string
  arquivo: string
  caminho: string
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
}

export type SituacaoRequisito = 'ATENDIDO' | 'PARCIAL' | 'NAO_ATENDIDO' | 'NAO_SEI'

export interface RespostaRequisito {
  requisito: string
  situacao: SituacaoRequisito
  observacao?: string
}

export interface PerfilUsuario {
  nome?: string
  cidade?: string
  estado?: string
  escolaridade?: string
  area_atuacao?: string
  resumo_livre?: string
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
  status: 'PENDENTE' | 'ENVIADO' | 'VALIDADO' | 'INCONSISTENTE'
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
  responsavel?: string
  prazo?: string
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
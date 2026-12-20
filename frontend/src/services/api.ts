import axios from 'axios'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000',
  timeout: 180000,
})

export const TIMEOUT_LLM = 300000

export function mensagemErro(error: unknown, fallback = 'Erro inesperado.'): string {
  if (!axios.isAxiosError(error)) {
    return error instanceof Error ? error.message : fallback
  }

  if (error.response) {
    const data: unknown = error.response.data
    const detail =
      typeof data === 'object' && data !== null && 'detail' in data
        ? data.detail
        : undefined
    if (typeof detail === 'string' && detail) return detail
    if (Array.isArray(detail)) {
      return detail
        .map((item) => {
          if (typeof item !== 'object' || item === null) return String(item)
          const location = 'loc' in item && Array.isArray(item.loc) ? item.loc.slice(1).join('.') : ''
          const message = 'msg' in item && typeof item.msg === 'string' ? item.msg : 'inválido'
          return location ? `${location}: ${message}` : message
        })
        .join('; ')
    }
    return `${fallback} (HTTP ${error.response.status})`
  }
  if (error.code === 'ECONNABORTED') {
    return 'A requisição demorou demais. O modelo pode estar lento; tente novamente.'
  }
  return 'Sem resposta do backend. Confirme se a API está rodando em localhost:8000.'
}

export function getApiErrorMessage(error: unknown, fallback: string): string {
  return mensagemErro(error, fallback)
}
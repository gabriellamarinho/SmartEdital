<script setup lang="ts">
import { ref } from 'vue'
import { Send } from 'lucide-vue-next'
import { api } from '@/services/api'

interface Mensagem {
  papel: 'user' | 'assistant'
  texto: string
}

const pergunta = ref('')
const enviando = ref(false)
const mensagens = ref<Mensagem[]>([
  { papel: 'assistant', texto: 'Faça uma pergunta sobre o edital selecionado.' },
])

async function enviar() {
  const texto = pergunta.value.trim()
  if (!texto || enviando.value) return

  mensagens.value.push({ papel: 'user', texto })
  pergunta.value = ''
  enviando.value = true

  try {
    const { data } = await api.post('/rag/perguntar', { pergunta: texto })
    mensagens.value.push({
      papel: 'assistant',
      texto: data.resposta || 'Sem resposta retornada pelo backend.',
    })
  } catch (err: any) {
    mensagens.value.push({
      papel: 'assistant',
      texto: err?.response?.data?.detail || 'Endpoint /rag/perguntar ainda não foi criado no backend.',
    })
  } finally {
    enviando.value = false
  }
}
</script>

<template>
  <div class="bg-white border border-slate-200 rounded-2xl shadow-xs flex flex-col h-[70vh]">
    <div class="flex-1 p-5 space-y-3 overflow-y-auto">
      <div
        v-for="(msg, i) in mensagens"
        :key="i"
        class="flex"
        :class="msg.papel === 'user' ? 'justify-end' : 'justify-start'"
      >
        <div
          class="max-w-[80%] px-4 py-2.5 rounded-2xl text-sm leading-relaxed"
          :class="
            msg.papel === 'user'
              ? 'bg-indigo-600 text-white'
              : 'bg-slate-100 text-slate-800'
          "
        >
          {{ msg.texto }}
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
        :disabled="enviando"
        class="px-4 py-2.5 rounded-xl bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-40 transition inline-flex items-center gap-1.5 text-sm font-medium"
      >
        <Send class="w-4 h-4" />
        {{ enviando ? '...' : 'Enviar' }}
      </button>
    </form>
  </div>
</template>
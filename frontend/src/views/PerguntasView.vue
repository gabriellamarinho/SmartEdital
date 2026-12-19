<script setup lang="ts">
import { ref } from 'vue'
import { Send } from 'lucide-vue-next'

interface Mensagem {
  papel: 'user' | 'assistant'
  texto: string
}

const pergunta = ref('')
const mensagens = ref<Mensagem[]>([
  { papel: 'assistant', texto: 'Faça uma pergunta sobre o edital selecionado.' },
])

function enviar() {
  const texto = pergunta.value.trim()
  if (!texto) return
  mensagens.value.push({ papel: 'user', texto })
  pergunta.value = ''
  // Aqui você chamará o endpoint RAG do FastAPI
  mensagens.value.push({
    papel: 'assistant',
    texto: 'Resposta simulada — conecte ao endpoint de chat RAG no backend.',
  })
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
        class="px-4 py-2.5 rounded-xl bg-indigo-600 text-white hover:bg-indigo-700 transition inline-flex items-center gap-1.5 text-sm font-medium"
      >
        <Send class="w-4 h-4" />
        Enviar
      </button>
    </form>
  </div>
</template>
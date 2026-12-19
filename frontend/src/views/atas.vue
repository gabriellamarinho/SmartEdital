<script setup lang="ts">
import { ref } from 'vue'
import { FileUp } from 'lucide-vue-next'

const arquivoAta = ref<File | null>(null)

function onFile(e: Event) {
  const input = e.target as HTMLInputElement
  arquivoAta.value = input.files?.[0] || null
}
</script>

<template>
  <section class="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-4">
    <div>
      <h2 class="text-sm font-semibold text-slate-800">Resumir ata de reunião</h2>
      <p class="text-xs text-slate-500">Extraia decisões, encaminhamentos, responsáveis e prazos.</p>
    </div>

    <label class="flex flex-col items-center justify-center border-2 border-dashed border-slate-200 hover:border-indigo-400 rounded-2xl p-8 cursor-pointer bg-slate-50/60 transition">
      <FileUp class="w-7 h-7 text-indigo-500 mb-2" />
      <span class="text-sm font-medium text-slate-700">
        {{ arquivoAta ? arquivoAta.name : 'Selecione o PDF da ata' }}
      </span>
      <input type="file" accept=".pdf" class="hidden" @change="onFile" />
    </label>

    <div class="flex justify-end">
      <button
        :disabled="!arquivoAta"
        class="px-4 py-2 rounded-xl text-sm font-medium bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-40 transition"
      >
        Gerar resumo
      </button>
    </div>
  </section>
</template>
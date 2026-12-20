<script setup lang="ts">
import { computed } from 'vue'
import { Award, CalendarDays, FileCheck2, Hash, Link2, ListChecks, Users, Wallet } from 'lucide-vue-next'
import type { EditalExtraido } from '@/types/edital'

const props = defineProps<{ edital: EditalExtraido }>()

const fatos = computed(() =>
  [
    { icone: Hash, rotulo: 'Número', valor: props.edital.numero_edital },
    { icone: Users, rotulo: 'Vagas', valor: props.edital.vagas },
    { icone: Wallet, rotulo: 'Valor / benefício', valor: props.edital.valor_bolsa_ou_beneficio },
    { icone: Users, rotulo: 'Público-alvo', valor: props.edital.publico_alvo },
  ].filter((f) => f.valor),
)

const blocos = computed(() =>
  [
    { icone: ListChecks, titulo: 'Requisitos de elegibilidade', itens: props.edital.requisitos_elegibilidade },
    { icone: FileCheck2, titulo: 'Documentos exigidos', itens: props.edital.documentos_exigidos },
    { icone: Award, titulo: 'Critérios de seleção', itens: props.edital.criterios_selecao ?? [] },
  ].filter((bloco) => bloco.itens.length > 0),
)
</script>

<template>
  <div class="space-y-5">
    <header>
      <h3 class="text-base font-semibold text-slate-900 leading-snug">{{ edital.titulo }}</h3>
      <p class="text-xs text-slate-500 mt-0.5">{{ edital.orgao_responsavel }}</p>
    </header>

    <p v-if="edital.resumo" class="text-sm text-slate-700 leading-relaxed">{{ edital.resumo }}</p>

    <dl v-if="fatos.length" class="grid grid-cols-1 sm:grid-cols-2 gap-3">
      <div
        v-for="fato in fatos"
        :key="fato.rotulo"
        class="rounded-xl bg-slate-50 border border-slate-100 px-3.5 py-2.5"
      >
        <dt class="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
          <component :is="fato.icone" class="w-3.5 h-3.5" />
          {{ fato.rotulo }}
        </dt>
        <dd class="text-sm text-slate-800 mt-1 leading-snug">{{ fato.valor }}</dd>
      </div>
    </dl>

    <div v-if="edital.datas_importantes.length">
      <h4 class="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">
        <CalendarDays class="w-3.5 h-3.5" /> Datas importantes
      </h4>
      <ul class="divide-y divide-slate-100 rounded-xl border border-slate-100">
        <li
          v-for="(data, index) in edital.datas_importantes"
          :key="index"
          class="px-3.5 py-2 flex flex-wrap justify-between gap-x-4 text-sm"
        >
          <span class="text-slate-700">{{ data.evento }}</span>
          <span class="font-medium text-indigo-700 tabular-nums">{{ data.data }}</span>
        </li>
      </ul>
    </div>

    <div v-for="bloco in blocos" :key="bloco.titulo">
      <h4 class="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">
        <component :is="bloco.icone" class="w-3.5 h-3.5" />
        {{ bloco.titulo }}
      </h4>
      <ul class="list-disc pl-5 space-y-1 text-sm text-slate-700">
        <li v-for="(item, index) in bloco.itens" :key="index">{{ item }}</li>
      </ul>
    </div>

    <div v-if="edital.como_se_inscrever" class="text-sm text-slate-700">
      <h4 class="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1">Como se inscrever</h4>
      <p class="leading-relaxed">{{ edital.como_se_inscrever }}</p>
      <a
        v-if="edital.link_inscricao"
        :href="edital.link_inscricao"
        target="_blank"
        rel="noopener noreferrer"
        class="inline-flex items-center gap-1 mt-1 text-xs font-medium text-indigo-600 hover:underline"
      >
        <Link2 class="w-3.5 h-3.5" />
        {{ edital.link_inscricao }}
      </a>
    </div>

    <div v-if="edital.recursos_e_contato" class="text-sm text-slate-700">
      <h4 class="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1">Recursos e contato</h4>
      <p class="leading-relaxed">{{ edital.recursos_e_contato }}</p>
    </div>
  </div>
</template>

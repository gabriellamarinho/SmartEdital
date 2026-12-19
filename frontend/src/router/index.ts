import { createRouter, createWebHistory } from 'vue-router'
// @ts-ignore - Importado pelo alias resolvido pelo Vite
import ImportarView from '../views/importarViews.vue'
// @ts-ignore - Importado pelo alias resolvido pelo Vite
import FormularioView from '../views/FormularioView.vue'
// @ts-ignore - Importado pelo alias resolvido pelo Vite
import PerguntasView from '../views/PerguntasView.vue'
// @ts-ignore - Importado pelo alias resolvido pelo Vite
import CheckupView from '../views/checkupView.vue'
// @ts-ignore - Importado pelo alias resolvido pelo Vite
import AtasView from '../views/atas.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', redirect: '/importar' },
    { path: '/importar', name: 'importar', component: ImportarView, meta: { title: 'Importar Edital' } },
    { path: '/formulario', name: 'formulario', component: FormularioView, meta: { title: 'Verificar Elegibilidade' } },
    { path: '/perguntas', name: 'perguntas', component: PerguntasView, meta: { title: 'Perguntas (RAG)' } },
    { path: '/checkup', name: 'checkup', component: CheckupView, meta: { title: 'Checkup de Documentos' } },
    { path: '/atas', name: 'atas', component: AtasView, meta: { title: 'Resumo de Atas' } },
  ],
})

export default router
import { createRouter, createWebHistory } from 'vue-router'
import Layout from '../layout/Layout.vue'
import Dashboard from '../views/Dashboard.vue'
import AgentLab from '../views/AgentLab.vue'
import Metrics from '../views/Metrics.vue'
import Traces from '../views/Traces.vue'
import Eval from '../views/Eval.vue'
import BadCases from '../views/BadCases.vue'
export default createRouter({history:createWebHistory(),routes:[{path:'/',component:Layout,children:[
  {path:'',component:Dashboard},{path:'agent',component:AgentLab},{path:'metrics',component:Metrics},{path:'traces',component:Traces},{path:'eval',component:Eval},{path:'bad-cases',component:BadCases}
]}]})

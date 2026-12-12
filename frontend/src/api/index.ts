import axios from 'axios'
export const api=axios.create({baseURL:'/api/v1'})
export async function getRuntime(){return (await api.get('/runtime')).data}
export async function getDashboard(){return (await api.get('/dashboard')).data}
export async function createTask(question:string){return (await api.post('/analysis/tasks',{question})).data}
export async function getTask(taskId:string){return (await api.get(`/analysis/tasks/${taskId}`)).data}
export async function getMetrics(){return (await api.get('/metrics')).data}
export async function getTraces(){return (await api.get('/traces')).data}
export async function runEval(){return (await api.post('/eval/run')).data}
export async function getBadCases(){return (await api.get('/bad-cases')).data}

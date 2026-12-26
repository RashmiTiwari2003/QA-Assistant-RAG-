import axios from "axios"

const backendBaseUrl = import.meta.env.VITE_BACKEND_BASE_URL

export type Source = {
    chunk_id: string
    section: string
    content: string
    filename: string
    similarity: number
    quote?: string | null
}

export type AskResponse = {
    success: boolean
    question: string
    answer: string
    not_covered: string | null
    answerable: boolean
    status: "answered" | "partial" | "gated" | "model_refused" | "unverified"
    sources: Source[]
    retrieved: Source[]
    top_similarity: number
    latency_ms: number
}

export type HealthResponse = {
    success: boolean
    ollama: boolean
    llm_model: string
    embedding_model: string
    llm_available: boolean
    embedding_available: boolean
    chunks_loaded: number
}

export type KnowledgeBaseSection = {
    chunk_id: string
    section: string
    filename: string
    words: number
}

// Local LLM answers can take 10-30s on a laptop
const api = axios.create({ baseURL: backendBaseUrl, timeout: 120000 })

export const askQuestion = async (question: string): Promise<AskResponse> => {
    const res = await api.post("ask", { question })
    return res.data
}

export const getHealth = async (): Promise<HealthResponse> => {
    const res = await api.get("health")
    return res.data
}

export const getKnowledgeBase = async (): Promise<KnowledgeBaseSection[]> => {
    const res = await api.get("knowledge-base")
    return res.data.sections
}

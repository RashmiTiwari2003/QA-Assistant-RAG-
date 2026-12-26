import { Box, Typography } from '@mui/material'
import { useEffect, useRef, useState } from 'react'
import { toast } from 'react-toastify'
import { askQuestion, getHealth, getKnowledgeBase } from '../utils/api'
import type { AskResponse, HealthResponse, KnowledgeBaseSection } from '../utils/api'
import { CHAPTER_QUESTIONS, SAMPLE_QUESTIONS } from '../utils/sampleQuestions'
import AnswerCard from '../components/AnswerCard'
import QuestionInput from '../components/QuestionInput'
import KnowledgeBaseSidebar from '../components/KnowledgeBaseSidebar'
import SuggestedQuestions from '../components/SuggestedQuestions'

const LOADING_STEPS = [
    "Searching the handbook...",
    "Reading the relevant sections...",
    "Writing a grounded answer...",
    "Checking the answer against its sources...",
]

type ChatMessage = {
    id: string
    question: string
    response?: AskResponse
    error?: boolean
}

const Assistant = () => {
    const [messages, setMessages] = useState<ChatMessage[]>([])
    const [question, setQuestion] = useState("")
    const [isLoading, setIsLoading] = useState(false)
    const [loadingStep, setLoadingStep] = useState(0)
    const [health, setHealth] = useState<HealthResponse | null>(null)
    const [sections, setSections] = useState<KnowledgeBaseSection[]>([])
    const [selectedChapter, setSelectedChapter] = useState<string | null>(null)
    const bottomRef = useRef<HTMLDivElement>(null)

    const chapterQuestions = selectedChapter ? CHAPTER_QUESTIONS[selectedChapter] ?? [] : []

    useEffect(() => {
        const loadInitialData = async () => {
            try {
                const [healthData, sectionData] = await Promise.all([getHealth(), getKnowledgeBase()])
                setHealth(healthData)
                setSections(sectionData)
                if (!healthData.ollama) {
                    toast.error("Ollama is not running. Start it with `ollama serve`.")
                }
            } catch (error) {
                console.log(error)
                toast.error("Can't reach the backend. Is the API running on port 8010?")
            }
        }
        loadInitialData()
    }, [])

    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: "smooth" })
    }, [messages, isLoading])

    // Cycle the loading text while the local model is working
    useEffect(() => {
        if (!isLoading) return
        setLoadingStep(0)
        const interval = setInterval(() => {
            setLoadingStep(prev => Math.min(prev + 1, LOADING_STEPS.length - 1))
        }, 4000)
        return () => clearInterval(interval)
    }, [isLoading])

    const handleAsk = async (text?: string) => {
        const q = (text ?? question).trim()
        if (q.length < 3 || isLoading) return

        const id = crypto.randomUUID()
        setMessages(prev => [...prev, { id, question: q }])
        setQuestion("")
        setIsLoading(true)

        try {
            const response = await askQuestion(q)
            setMessages(prev => prev.map(m => m.id === id ? { ...m, response } : m))
        } catch (error) {
            console.log(error)
            setMessages(prev => prev.map(m => m.id === id ? { ...m, error: true } : m))
            toast.error("Something went wrong while answering. Please try again.")
        } finally {
            setIsLoading(false)
        }
    }

    return (
        <Box className="flex h-screen">
            <KnowledgeBaseSidebar
                sections={sections}
                health={health}
                selectedChapter={selectedChapter}
                onSelectChapter={setSelectedChapter}
            />

            <Box className="flex min-w-0 flex-1 flex-col">
                <Box className="flex-1 overflow-y-auto">
                    <Box className="mx-auto flex max-w-3xl flex-col gap-6 px-4 py-8">
                        {messages.length === 0 && (
                            <Box className="mt-[8vh] flex flex-col items-center gap-4 text-center">
                                <Typography sx={{ fontSize: "1.6rem", fontWeight: 600 }}>
                                    Acme HR Assistant
                                </Typography>
                                <Typography sx={{ fontSize: "0.95rem", color: "#6B6A70", maxWidth: 520 }}>
                                    Ask a question about the Acme Corp employee handbook. Answers come only from the
                                    handbook, with the exact source quoted. If the handbook doesn't cover it, the
                                    assistant will say so instead of guessing.
                                </Typography>
                                <Box className="mt-2">
                                    <SuggestedQuestions
                                        questions={chapterQuestions.length ? chapterQuestions : SAMPLE_QUESTIONS}
                                        title={chapterQuestions.length ? `Suggested questions · ${selectedChapter}` : undefined}
                                        onClear={() => setSelectedChapter(null)}
                                        onAsk={handleAsk}
                                        disabled={isLoading}
                                        centered
                                    />
                                </Box>
                            </Box>
                        )}

                        {messages.map(message => (
                            <Box key={message.id} className="flex flex-col gap-3">
                                <Box
                                    className="max-w-[85%] self-end rounded-2xl px-4 py-2.5"
                                    sx={{ backgroundColor: "#1A191C", color: "#fff", fontSize: "0.95rem" }}
                                >
                                    {message.question}
                                </Box>

                                {message.response && <AnswerCard response={message.response} />}

                                {message.error && (
                                    <Typography sx={{ fontSize: "0.85rem", color: "#B3261E" }}>
                                        Couldn't get an answer. Check that the backend and Ollama are running.
                                    </Typography>
                                )}

                                {!message.response && !message.error && isLoading && (
                                    <Box className="flex items-center gap-2" sx={{ color: "#6B6A70", fontSize: "0.85rem" }}>
                                        <span className="inline-block h-2 w-2 animate-pulse rounded-full bg-neutral-500" />
                                        {LOADING_STEPS[loadingStep]}
                                        <span className="text-xs">(local model, ~15s)</span>
                                    </Box>
                                )}
                            </Box>
                        ))}
                        <div ref={bottomRef} />
                    </Box>
                </Box>

                <Box className="mx-auto flex w-full max-w-3xl flex-col gap-3 px-4 pb-5">
                    {messages.length > 0 && chapterQuestions.length > 0 && (
                        <SuggestedQuestions
                            questions={chapterQuestions}
                            title={`Suggested questions · ${selectedChapter}`}
                            onClear={() => setSelectedChapter(null)}
                            onAsk={handleAsk}
                            disabled={isLoading}
                        />
                    )}
                    <QuestionInput value={question} onChange={setQuestion} onSubmit={() => handleAsk()} isLoading={isLoading} />
                    <Typography sx={{ mt: -0.5, textAlign: "center", fontSize: "0.7rem", color: "#6B6A70" }}>
                        Answers are generated by a local model from the handbook only. Verify important details with HR.
                    </Typography>
                </Box>
            </Box>
        </Box>
    )
}

export default Assistant

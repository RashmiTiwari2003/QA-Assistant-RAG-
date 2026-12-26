import { Box, Chip, Collapse, Typography } from '@mui/material'
import MenuBookOutlinedIcon from "@mui/icons-material/MenuBookOutlined";
import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import type { HealthResponse, KnowledgeBaseSection } from '../utils/api'

type KnowledgeBaseSidebarProps = {
    sections: KnowledgeBaseSection[]
    health: HealthResponse | null
    selectedChapter: string | null
    onSelectChapter: (chapter: string | null) => void
}

type Chapter = {
    name: string
    topics: string[]
}

// Group "Time > Paid time off (PTO)" style paths into chapters with their topic names
const groupByChapter = (sections: KnowledgeBaseSection[]): Chapter[] => {
    const chapters = new Map<string, Set<string>>()
    for (const { section } of sections) {
        const [chapter, ...rest] = section.split(" > ")
        if (!chapters.has(chapter)) chapters.set(chapter, new Set())
        if (rest.length) chapters.get(chapter)!.add(rest[rest.length - 1])
    }
    return Array.from(chapters, ([name, topics]) => ({ name, topics: Array.from(topics) }))
}

const KnowledgeBaseSidebar = ({ sections, health, selectedChapter, onSelectChapter }: KnowledgeBaseSidebarProps) => {
    const chapters = groupByChapter(sections)
    const isOnline = !!health?.ollama && health.llm_available && health.embedding_available

    return (
        <Box
            component="aside"
            className="hidden h-screen w-72 shrink-0 flex-col gap-4 overflow-y-auto bg-white p-5 md:flex"
            sx={{ borderRight: "1px solid #0000001A" }}
        >
            <Box className="flex items-center gap-2">
                <MenuBookOutlinedIcon sx={{ fontSize: "1.2rem" }} />
                <Typography sx={{ fontWeight: 600, fontSize: "0.95rem" }}>What you can ask about</Typography>
            </Box>

            <Typography sx={{ fontSize: "0.72rem", color: "#6B6A70", mt: -1 }}>
                Acme Corp Employee Handbook, {sections.length} sections. Pick a chapter to see suggested questions.
            </Typography>

            <Box className="flex flex-col gap-0.5">
                {chapters.map(chapter => {
                    const isSelected = chapter.name === selectedChapter
                    return (
                        <Box key={chapter.name}>
                            <Box
                                component="button"
                                onClick={() => onSelectChapter(isSelected ? null : chapter.name)}
                                className="flex w-full cursor-pointer items-center gap-2 rounded-lg px-2 py-1.5 text-left transition-colors hover:bg-neutral-100"
                                sx={{ backgroundColor: isSelected ? "#F1F0F3" : "transparent", border: "none" }}
                            >
                                <Typography sx={{ flex: 1, fontSize: "0.8rem", fontWeight: isSelected ? 600 : 400, color: "#1A191C" }}>
                                    {chapter.name}
                                </Typography>
                                {chapter.topics.length > 0 && (
                                    <>
                                        <Typography sx={{ fontSize: "0.7rem", color: "#6B6A70" }}>{chapter.topics.length}</Typography>
                                        <ExpandMoreIcon
                                            sx={{
                                                fontSize: "1rem",
                                                color: "#6B6A70",
                                                transform: isSelected ? "rotate(180deg)" : "none",
                                                transition: "transform 0.2s",
                                            }}
                                        />
                                    </>
                                )}
                            </Box>

                            {chapter.topics.length > 0 && (
                                <Collapse in={isSelected} timeout={250}>
                                    <Box className="mb-1 ml-2 flex flex-col border-l pl-3" sx={{ borderColor: "#0000001A" }}>
                                        {chapter.topics.map(topic => (
                                            <Typography key={topic} sx={{ fontSize: "0.72rem", color: "#6B6A70", py: 0.25 }}>
                                                {topic}
                                            </Typography>
                                        ))}
                                    </Box>
                                </Collapse>
                            )}
                        </Box>
                    )
                })}
            </Box>

            <Box className="mt-auto flex flex-col gap-1 pt-2">
                <Chip
                    size="small"
                    label={isOnline ? "Model online" : "Model offline"}
                    sx={{
                        alignSelf: "flex-start",
                        fontSize: "0.7rem",
                        backgroundColor: isOnline ? "#E8F5EC" : "#FDECEC",
                        color: isOnline ? "#1E7B3A" : "#B3261E",
                    }}
                />
                {health && (
                    <Typography sx={{ fontSize: "0.7rem", color: "#6B6A70" }}>
                        {health.llm_model} · {health.embedding_model} (Ollama)
                    </Typography>
                )}
            </Box>
        </Box>
    )
}

export default KnowledgeBaseSidebar

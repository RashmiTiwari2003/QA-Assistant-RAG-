import { Box, Chip, Typography } from '@mui/material'
import MenuBookOutlinedIcon from "@mui/icons-material/MenuBookOutlined";
import type { HealthResponse, KnowledgeBaseSection } from '../utils/api'

type KnowledgeBaseSidebarProps = {
    sections: KnowledgeBaseSection[]
    health: HealthResponse | null
}

const KnowledgeBaseSidebar = ({ sections, health }: KnowledgeBaseSidebarProps) => {
    // Show each top-level topic once, e.g. "Time", "Benefits and perks"
    const topics = Array.from(new Set(sections.map(s => s.section.split(" > ")[0])))
    const isOnline = !!health?.ollama && health.llm_available && health.embedding_available

    return (
        <Box
            component="aside"
            className="hidden h-screen w-72 shrink-0 flex-col gap-4 overflow-y-auto bg-white p-5 md:flex"
            sx={{ borderRight: "1px solid #0000001A" }}
        >
            <Box className="flex items-center gap-2">
                <MenuBookOutlinedIcon sx={{ fontSize: "1.2rem" }} />
                <Typography sx={{ fontWeight: 600, fontSize: "0.95rem" }}>Knowledge base</Typography>
            </Box>

            <Box>
                <Typography sx={{ fontSize: "0.8rem", fontWeight: 500 }}>Acme Corp Employee Handbook</Typography>
                <Typography sx={{ fontSize: "0.72rem", color: "#6B6A70", mt: 0.5 }}>
                    {sections.length} sections indexed. Answers come only from this document.
                </Typography>
            </Box>

            <Box className="flex flex-col gap-1">
                {topics.map(topic => (
                    <Typography key={topic} sx={{ fontSize: "0.78rem", color: "#3A393E", py: 0.5, borderBottom: "1px solid #0000000D" }}>
                        {topic}
                    </Typography>
                ))}
            </Box>

            <Box className="mt-auto flex flex-col gap-1">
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

import { Box, Chip, Collapse, Typography } from '@mui/material'
import { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import CheckCircleOutlineRoundedIcon from "@mui/icons-material/CheckCircleOutlineRounded";
import HelpOutlineRoundedIcon from "@mui/icons-material/HelpOutlineRounded";
import KeyboardArrowDownRoundedIcon from "@mui/icons-material/KeyboardArrowDownRounded";
import type { AskResponse } from '../utils/api'
import SourceList from './SourceList'

const STATUS_LABELS: Record<AskResponse["status"], string> = {
    answered: "Answered from handbook",
    gated: "Not in knowledge base",
    model_refused: "Not in knowledge base",
    unverified: "Not in knowledge base (answer could not be verified)",
}

const AnswerCard = ({ response }: { response: AskResponse }) => {
    const [showDetails, setShowDetails] = useState(false)
    const isAnswered = response.answerable

    return (
        <Box
            className="rounded-2xl bg-white p-4"
            sx={{ border: isAnswered ? "1px solid #0000001A" : "1px solid #F2C94C", maxWidth: "100%" }}
        >
            <Chip
                size="small"
                icon={isAnswered ? <CheckCircleOutlineRoundedIcon /> : <HelpOutlineRoundedIcon />}
                label={STATUS_LABELS[response.status]}
                sx={{
                    mb: 1.5,
                    fontWeight: 500,
                    fontSize: "0.75rem",
                    backgroundColor: isAnswered ? "#E8F5EC" : "#FFF6DD",
                    color: isAnswered ? "#1E7B3A" : "#8A6100",
                    "& .MuiChip-icon": { color: isAnswered ? "#1E7B3A" : "#8A6100" },
                }}
            />

            <Box className="markdown-answer" sx={{ fontSize: "0.95rem", lineHeight: 1.6 }}>
                <ReactMarkdown>{response.answer}</ReactMarkdown>
            </Box>

            {response.sources.length > 0 && (
                <Box mt={2}>
                    <Typography sx={{ fontSize: "0.75rem", fontWeight: 600, color: "#6B6A70", mb: 1, textTransform: "uppercase", letterSpacing: "0.04em" }}>
                        Sources
                    </Typography>
                    <SourceList sources={response.sources} showQuote />
                </Box>
            )}

            <Box
                mt={2}
                onClick={() => setShowDetails(prev => !prev)}
                className="flex cursor-pointer items-center gap-1 select-none"
                sx={{ color: "#6B6A70", fontSize: "0.75rem" }}
            >
                <KeyboardArrowDownRoundedIcon
                    sx={{ fontSize: "1rem", transform: showDetails ? "rotate(180deg)" : "none", transition: "transform 0.2s" }}
                />
                {(response.latency_ms / 1000).toFixed(1)}s · best match {response.top_similarity.toFixed(2)} · {response.retrieved.length} sections searched
            </Box>

            <Collapse in={showDetails}>
                <Box mt={1.5}>
                    <Typography sx={{ fontSize: "0.75rem", color: "#6B6A70", mb: 1 }}>
                        Retrieved sections (what the model was allowed to read):
                    </Typography>
                    <SourceList sources={response.retrieved} />
                </Box>
            </Collapse>
        </Box>
    )
}

export default AnswerCard

import { Box, Collapse, Typography } from '@mui/material'
import { useState } from 'react'
import DescriptionOutlinedIcon from "@mui/icons-material/DescriptionOutlined";
import type { Source } from '../utils/api'

const SourceItem = ({ source, showQuote }: { source: Source, showQuote: boolean }) => {
    const [expanded, setExpanded] = useState(false)

    return (
        <Box className="rounded-xl p-3" sx={{ backgroundColor: "#F7F7F8", border: "1px solid #0000000D" }}>
            <Box
                className="flex cursor-pointer items-center justify-between gap-2"
                onClick={() => setExpanded(prev => !prev)}
            >
                <Box className="flex min-w-0 items-center gap-2">
                    <DescriptionOutlinedIcon sx={{ fontSize: "1rem", color: "#6B6A70" }} />
                    <Typography noWrap sx={{ fontSize: "0.8rem", fontWeight: 500 }}>
                        {source.section}
                    </Typography>
                </Box>
                <Typography sx={{ fontSize: "0.7rem", color: "#6B6A70", flexShrink: 0 }}>
                    {expanded ? "Hide" : "Show"} section
                </Typography>
            </Box>

            {showQuote && source.quote && (
                <Typography
                    sx={{ mt: 1, fontSize: "0.82rem", fontStyle: "italic", color: "#3A393E", borderLeft: "3px solid #1A191C", pl: 1.5 }}
                >
                    “{source.quote}”
                </Typography>
            )}

            <Collapse in={expanded}>
                <Typography sx={{ mt: 1, fontSize: "0.8rem", color: "#3A393E", whiteSpace: "pre-wrap" }}>
                    {source.content}
                </Typography>
                <Typography sx={{ mt: 1, fontSize: "0.7rem", color: "#6B6A70" }}>
                    {source.filename} · {source.chunk_id} · similarity {source.similarity.toFixed(2)}
                </Typography>
            </Collapse>
        </Box>
    )
}

const SourceList = ({ sources, showQuote = false }: { sources: Source[], showQuote?: boolean }) => {
    return (
        <Box className="flex flex-col gap-2">
            {sources.map(source => (
                <SourceItem key={source.chunk_id} source={source} showQuote={showQuote} />
            ))}
        </Box>
    )
}

export default SourceList

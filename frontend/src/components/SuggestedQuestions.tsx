import { Box, Chip, Typography } from '@mui/material'

type SuggestedQuestionsProps = {
    questions: string[]
    onAsk: (question: string) => void
    title?: string
    onClear?: () => void
    disabled?: boolean
    centered?: boolean
}

const SuggestedQuestions = ({ questions, onAsk, title, onClear, disabled, centered }: SuggestedQuestionsProps) => {
    return (
        <Box className={`flex flex-col gap-2 ${centered ? "items-center" : ""}`}>
            {title && (
                <Box className="flex items-center gap-2">
                    <Typography sx={{ fontSize: "0.75rem", color: "#6B6A70" }}>{title}</Typography>
                    {onClear && (
                        <Typography
                            component="button"
                            onClick={onClear}
                            sx={{ fontSize: "0.75rem", color: "#6B6A70", textDecoration: "underline", cursor: "pointer", background: "none", border: "none", p: 0 }}
                        >
                            Clear
                        </Typography>
                    )}
                </Box>
            )}
            <Box className={`flex flex-wrap gap-2 ${centered ? "justify-center" : ""}`}>
                {questions.map(question => (
                    <Chip
                        key={question}
                        label={question}
                        onClick={() => onAsk(question)}
                        disabled={disabled}
                        variant="outlined"
                        sx={{ fontSize: "0.8rem", height: "auto", py: 0.75, "& .MuiChip-label": { whiteSpace: "normal" } }}
                    />
                ))}
            </Box>
        </Box>
    )
}

export default SuggestedQuestions

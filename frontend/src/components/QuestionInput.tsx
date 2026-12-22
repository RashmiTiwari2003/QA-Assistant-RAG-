import { Box, CircularProgress, IconButton, TextField } from '@mui/material'
import ArrowUpwardRoundedIcon from "@mui/icons-material/ArrowUpwardRounded";

type QuestionInputProps = {
    value: string
    onChange: (value: string) => void
    onSubmit: () => void
    isLoading: boolean
}

const QuestionInput = ({ value, onChange, onSubmit, isLoading }: QuestionInputProps) => {
    const handleKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault()
            onSubmit()
        }
    }

    return (
        <Box
            className="flex items-end gap-2 rounded-2xl bg-white p-2 pl-4"
            sx={{ border: "1px solid #0000001A", boxShadow: "0 2px 12px #0000000A" }}
        >
            <TextField
                fullWidth
                multiline
                maxRows={4}
                variant="standard"
                placeholder="Ask about leave, benefits, expenses, conduct..."
                value={value}
                onChange={e => onChange(e.target.value)}
                onKeyDown={handleKeyDown}
                disabled={isLoading}
                slotProps={{ input: { disableUnderline: true, sx: { fontSize: "0.95rem", py: 1 } } }}
            />
            <IconButton
                onClick={onSubmit}
                disabled={isLoading || value.trim().length < 3}
                aria-label="Ask"
                sx={{
                    backgroundColor: "#1A191C",
                    color: "#fff",
                    "&:hover": { backgroundColor: "#3A393E" },
                    "&.Mui-disabled": { backgroundColor: "#0000001A", color: "#fff" },
                }}
            >
                {isLoading ? <CircularProgress size={20} sx={{ color: "#fff" }} /> : <ArrowUpwardRoundedIcon />}
            </IconButton>
        </Box>
    )
}

export default QuestionInput

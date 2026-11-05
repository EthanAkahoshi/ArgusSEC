const EXAMPLES = [
  'What was AWS operating income in Amazon fiscal 2024, and how did it compare with 2023?',
  'How did the AWS operating margin change from fiscal 2023 to fiscal 2024?',
  "What do Apple's filings say about dependence on third-party manufacturers?",
]

export default function EmptyState({ onAsk }: { onAsk: (question: string) => void }) {
  return (
    <div className="mx-auto w-full max-w-[640px] px-6 pt-[72px] pb-8">
      <h1 className="m-0 mb-2 text-[28px] leading-tight font-semibold tracking-tight">Ask about the filings</h1>
      <p className="m-0 mb-7 text-muted-foreground">
        Covers 10-K filings from Apple, Amazon, Alphabet, Microsoft and NVIDIA, FY2021–25. Every answer cites the filing
        and page it came from. If the filings don't cover something, Document Copilot says so.
      </p>
      <h2 className="m-0 mb-2.5 text-[13px] font-medium text-muted-foreground">Try a question</h2>
      <div className="flex flex-col gap-2">
        {EXAMPLES.map((example) => (
          <button
            key={example}
            type="button"
            onClick={() => onAsk(example)}
            className="min-h-12 w-full rounded-lg border border-input bg-card px-3.5 py-2.5 text-left text-[15px] hover:border-primary hover:bg-muted"
          >
            {example}
          </button>
        ))}
      </div>
    </div>
  )
}

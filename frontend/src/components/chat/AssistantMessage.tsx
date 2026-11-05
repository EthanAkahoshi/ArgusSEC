import AnswerText from '@/components/chat/AnswerText'
import Notice from '@/components/chat/Notice'
import StatusTimeline from '@/components/chat/StatusTimeline'
import { citationData, type CopilotMessage, failureReason, messageText, statusRows } from '@/lib/chat-types'

const SEARCHING = /^Searching /

function sourceCount(count: number): string {
  if (count === 0) return 'No sources'
  return count === 1 ? '1 source' : `${count} sources`
}

// Deliberately counts sources and never says "verified": the checks prove a quote exists, not that it supports the claim.
function summaryOf(message: CopilotMessage): string {
  const data = citationData(message)
  const rows = statusRows(message)
  const searches = rows.filter((row) => SEARCHING.test(row.label))
  const searched = searches.length === 1 ? searches[0].label.replace(SEARCHING, 'searched ') : `${searches.length} searches`
  const head = data ? sourceCount(data.citations.length) : failureReason(message) === 'grounding' ? 'Answer withheld' : 'Stopped early'
  return searches.length ? `${head} · ${searched}` : head
}

type Props = {
  message: CopilotMessage
  running: boolean
  selected: number | null
  onSelect: (number: number) => void
}

export default function AssistantMessage({ message, running, selected, onSelect }: Props) {
  const text = messageText(message)
  const data = citationData(message)

  return (
    <>
      <StatusTimeline rows={statusRows(message)} running={running && !text} summary={summaryOf(message)} />
      {data?.insufficient_evidence && (
        <Notice tone="warning" title="The filings don't fully answer this" body="This answer covers only what the filings show." />
      )}
      {text && (
        <AnswerText
          text={text}
          citationNumbers={data?.citations.map((citation) => citation.number) ?? []}
          selected={selected}
          onSelect={onSelect}
        />
      )}
    </>
  )
}

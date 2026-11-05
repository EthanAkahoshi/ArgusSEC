import type { FormEvent } from 'react'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'

type Props = {
  onSend: (text: string) => void
  placeholder?: string
  busy?: boolean
  onStop?: () => void
}

export default function Composer({ onSend, placeholder = 'Ask about the filings…', busy = false, onStop }: Props) {
  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const text = String(new FormData(form).get('message')).trim()
    if (!text || busy) return
    onSend(text)
    form.reset()
  }

  return (
    <form onSubmit={handleSubmit} className="mx-auto flex w-full max-w-[680px] gap-2 px-6 pt-3 pb-5">
      <label htmlFor="message" className="sr-only">
        Message
      </label>
      <Input id="message" name="message" placeholder={placeholder} autoComplete="off" className="h-11 px-3.5 md:text-base" />
      {busy ? (
        <Button type="button" variant="outline" className="h-11 px-4" onClick={onStop}>
          Stop
        </Button>
      ) : (
        <Button type="submit" className="h-11 px-4">
          Send
        </Button>
      )}
    </form>
  )
}

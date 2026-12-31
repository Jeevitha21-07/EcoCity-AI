import React, { useState, useRef, useEffect } from 'react'
import { Send, Bot, User, Sparkles, Info, RotateCcw } from 'lucide-react'
import { aiAPI } from '../api/client'
import { SimpleMarkdown } from '../components/UI'

const SUGGESTIONS = [
  'How should plastic waste be recycled?',
  'What is the best way to manage organic waste?',
  'How can our city reduce waste generation?',
  'Which waste categories have the highest recycling potential?',
]

export default function AIAssistantPage() {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content:
        'Hello! I am the **EcoCity AI Waste Assistant**. I use live metrics from your municipal waste database and role-based prompts to answer sustainability questions. Try one of the suggested prompts below!',
      provider: null,
      isFallback: false,
    },
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [contextSnap, setContextSnap] = useState(null)
  const [aiStatus, setAiStatus] = useState(null)
  const bottomRef = useRef(null)

  useEffect(() => {
    aiAPI.status().then((res) => setAiStatus(res.data)).catch(() => {})
  }, [])

  const handleClear = () => {
    setMessages([
      {
        role: 'assistant',
        content:
          'Chat cleared. Ask any question about recycling pathways, city waste statistics, or sustainability strategies.',
        provider: null,
        isFallback: false,
      },
    ])
    setContextSnap(null)
  }

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  const sendMessage = async (textToSend) => {
    const text = (textToSend ?? input).trim()
    if (!text || loading) return
    setInput('')

    const history = messages.map((m) => ({ role: m.role, content: m.content }))
    setMessages((prev) => [...prev, { role: 'user', content: text }])
    setLoading(true)

    try {
      const res = await aiAPI.chat({ message: text, history })
      if (res.data.context_summary) setContextSnap(res.data.context_summary)
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.data.reply,
          provider: res.data.provider,
          isFallback: res.data.is_fallback,
          providerError: res.data.provider_error,
        },
      ])
    } catch (err) {
      const detail = err?.response?.data?.detail || 'Could not reach the backend AI endpoint right now.'
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `**Provider Error:** ${detail}`,
          provider: 'Error',
          isFallback: true,
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-4 h-[calc(100vh-8.5rem)] flex flex-col">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">AI Waste Assistant</h1>
          <p className="text-sm text-slate-500">
            Context-aware &amp; role-based chatbot routed securely through the FastAPI backend.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 self-start">
          {contextSnap && (
            <span className="text-xs px-3 py-1.5 rounded-full bg-eco-50 text-eco-800 border border-eco-200 font-medium">
              Live DB: {contextSnap.total_records} records • {Number(contextSnap.recycling_percentage).toFixed(1)}% recycled
            </span>
          )}
          <span className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-full bg-slate-100 text-slate-600 border border-slate-200">
            <Info className="w-3.5 h-3.5" />
            Keys stay server-side
          </span>
          <button type="button" onClick={handleClear} className="btn-secondary text-xs px-3 py-1.5">
            <RotateCcw className="w-3.5 h-3.5" />
            Clear Chat
          </button>
        </div>
      </div>

      {/* Provider Status Banner */}
      {aiStatus && (
        <div
          className={`px-3.5 py-2 rounded-lg text-xs border flex items-center justify-between gap-2 ${
            aiStatus.active_mode === 'live_llm'
              ? 'bg-eco-50 border-eco-200 text-eco-800'
              : 'bg-amber-50 border-amber-200 text-amber-800'
          }`}
        >
          <span>
            <strong>{aiStatus.active_mode === 'live_llm' ? 'Live LLM Active:' : 'Fallback Mode Active:'}</strong>{' '}
            {aiStatus.notice}
          </span>
        </div>
      )}

      {/* Suggestion Chips */}
      <div className="flex flex-wrap gap-2">
        {SUGGESTIONS.map((s) => (
          <button
            key={s}
            type="button"
            onClick={() => sendMessage(s)}
            className="text-xs px-3 py-1.5 rounded-full bg-white border border-eco-200 text-eco-800 hover:bg-eco-50 transition-colors flex items-center gap-1"
          >
            <Sparkles className="w-3 h-3" />
            {s}
          </button>
        ))}
      </div>

      {/* Chat Container */}
      <div className="card flex-1 flex flex-col overflow-hidden">
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {messages.map((msg, idx) => (
            <div key={idx} className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              {msg.role === 'assistant' && (
                <div className="w-8 h-8 rounded-lg bg-eco-700 text-white flex items-center justify-center shrink-0">
                  <Bot className="w-4 h-4" />
                </div>
              )}
              <div
                className={`max-w-[82%] rounded-2xl px-4 py-3 text-sm ${
                  msg.role === 'user'
                    ? 'bg-eco-700 text-white rounded-br-sm'
                    : 'bg-slate-50 border border-slate-200 text-slate-800 rounded-bl-sm'
                }`}
              >
                {msg.role === 'user' ? (
                  <p>{msg.content}</p>
                ) : (
                  <>
                    <SimpleMarkdown content={msg.content} />
                    {msg.provider && (
                      <div className="mt-2 pt-2 border-t border-slate-200/80 space-y-1 text-[10px] text-slate-500">
                        <div className="flex items-center gap-2">
                          <span
                            className={`px-1.5 py-0.5 rounded font-medium ${
                              msg.isFallback ? 'bg-amber-100 text-amber-800' : 'bg-eco-100 text-eco-800'
                            }`}
                          >
                            {msg.isFallback ? `Fallback • ${msg.provider}` : `Live LLM • ${msg.provider}`}
                          </span>
                        </div>
                        {msg.providerError && (
                          <p className="text-amber-700">Provider notice: {msg.providerError}</p>
                        )}
                      </div>
                    )}
                  </>
                )}
              </div>
              {msg.role === 'user' && (
                <div className="w-8 h-8 rounded-lg bg-slate-200 text-slate-700 flex items-center justify-center shrink-0">
                  <User className="w-4 h-4" />
                </div>
              )}
            </div>
          ))}
          {loading && (
            <div className="flex gap-3 items-center text-xs text-slate-500">
              <div className="w-8 h-8 rounded-lg bg-eco-100 text-eco-700 flex items-center justify-center">
                <Bot className="w-4 h-4 animate-pulse" />
              </div>
              <span>Analyzing live city waste context and composing reply...</span>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault()
            sendMessage()
          }}
          className="p-3 border-t border-slate-200 bg-slate-50 flex gap-2"
        >
          <input
            type="text"
            className="input-field flex-1"
            placeholder="Ask about recycling strategies, organic waste, plastic sorting, or city metrics..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
          <button type="submit" disabled={loading || !input.trim()} className="btn-primary px-5">
            <Send className="w-4 h-4" />
            Send
          </button>
        </form>
      </div>
    </div>
  )
}

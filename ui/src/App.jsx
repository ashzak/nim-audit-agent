import { useState, useEffect, useRef } from 'react'
import ReactMarkdown from 'react-markdown'
import { Send, Loader2, Wrench, Settings, AlertTriangle, CheckCircle, Info, XCircle } from 'lucide-react'

const API_BASE = '/api'

function App() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [provider, setProvider] = useState('none')
  const [providers, setProviders] = useState([])
  const [tools, setTools] = useState([])
  const [showTools, setShowTools] = useState(false)
  const [showSettings, setShowSettings] = useState(false)
  const messagesEndRef = useRef(null)

  useEffect(() => {
    fetchProviders()
    fetchTools()
  }, [])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const fetchProviders = async () => {
    try {
      const res = await fetch(`${API_BASE}/providers`)
      const data = await res.json()
      setProviders(data)
      // Keep 'none' as default for fast responses
      // User can manually select an AI provider if desired
    } catch (e) {
      console.error('Failed to fetch providers:', e)
    }
  }

  const fetchTools = async () => {
    try {
      const res = await fetch(`${API_BASE}/tools`)
      const data = await res.json()
      setTools(data)
    } catch (e) {
      console.error('Failed to fetch tools:', e)
    }
  }

  const sendMessage = async () => {
    if (!input.trim() || loading) return

    const userMessage = { role: 'user', content: input }
    setMessages(prev => [...prev, userMessage])
    setInput('')
    setLoading(true)

    try {
      const res = await fetch(`${API_BASE}/query`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: input, provider }),
      })

      const data = await res.json()

      if (!res.ok) {
        throw new Error(data.detail || 'Request failed')
      }

      const assistantMessage = {
        role: 'assistant',
        content: data.report,
        meta: {
          riskLevel: data.risk_level,
          riskScore: data.risk_score,
          factsCount: data.facts_count,
          toolsCalled: data.tools_called,
        },
      }
      setMessages(prev => [...prev, assistantMessage])
    } catch (e) {
      setMessages(prev => [...prev, {
        role: 'error',
        content: `Error: ${e.message}`,
      }])
    } finally {
      setLoading(false)
    }
  }

  const runTool = async (toolName, args) => {
    setLoading(true)
    setShowTools(false)

    const userMessage = { role: 'user', content: `Running tool: ${toolName}` }
    setMessages(prev => [...prev, userMessage])

    try {
      const res = await fetch(`${API_BASE}/run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tool: toolName, args }),
      })

      const data = await res.json()

      if (!res.ok) {
        throw new Error(data.detail || 'Request failed')
      }

      const factsContent = data.facts.map(f =>
        `**[${f.severity.toUpperCase()}]** ${f.title}\n${f.detail}`
      ).join('\n\n')

      const assistantMessage = {
        role: 'assistant',
        content: `## Tool Results: ${toolName}\n\n${factsContent}`,
        meta: {
          riskLevel: data.risk_level,
          riskScore: data.risk_score,
          factsCount: data.facts.length,
        },
      }
      setMessages(prev => [...prev, assistantMessage])
    } catch (e) {
      setMessages(prev => [...prev, {
        role: 'error',
        content: `Error: ${e.message}`,
      }])
    } finally {
      setLoading(false)
    }
  }

  const getRiskColor = (level) => {
    switch (level) {
      case 'critical': return 'text-red-500'
      case 'high': return 'text-orange-500'
      case 'medium': return 'text-yellow-500'
      case 'low': return 'text-green-500'
      default: return 'text-gray-400'
    }
  }

  const getRiskIcon = (level) => {
    switch (level) {
      case 'critical': return <XCircle className="w-4 h-4" />
      case 'high': return <AlertTriangle className="w-4 h-4" />
      case 'medium': return <Info className="w-4 h-4" />
      case 'low': return <CheckCircle className="w-4 h-4" />
      default: return <Info className="w-4 h-4" />
    }
  }

  return (
    <div className="flex flex-col h-screen max-w-5xl mx-auto">
      {/* Header */}
      <header className="flex items-center justify-between p-4 border-b border-gray-800">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-green-600 rounded-lg flex items-center justify-center">
            <span className="text-xl font-bold">N</span>
          </div>
          <div>
            <h1 className="text-lg font-semibold">NIM Audit Agent</h1>
            <p className="text-xs text-gray-400">NVIDIA NIM Container Auditing</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowTools(!showTools)}
            className="p-2 hover:bg-gray-800 rounded-lg transition"
            title="Tools"
          >
            <Wrench className="w-5 h-5" />
          </button>
          <button
            onClick={() => setShowSettings(!showSettings)}
            className="p-2 hover:bg-gray-800 rounded-lg transition"
            title="Settings"
          >
            <Settings className="w-5 h-5" />
          </button>
        </div>
      </header>

      {/* Settings Panel */}
      {showSettings && (
        <div className="p-4 bg-gray-800 border-b border-gray-700">
          <h3 className="font-semibold mb-2">LLM Provider</h3>
          <div className="flex gap-2 flex-wrap">
            {providers.map(p => (
              <button
                key={p.name}
                onClick={() => setProvider(p.name)}
                disabled={!p.available}
                className={`px-3 py-1.5 rounded text-sm transition ${
                  provider === p.name
                    ? 'bg-green-600 text-white'
                    : p.available
                    ? 'bg-gray-700 hover:bg-gray-600'
                    : 'bg-gray-700 text-gray-500 cursor-not-allowed'
                }`}
              >
                {p.name}
                {!p.available && ' (unavailable)'}
              </button>
            ))}
          </div>
          <p className="text-xs text-gray-400 mt-2">
            Current: {providers.find(p => p.name === provider)?.description || provider}
          </p>
        </div>
      )}

      {/* Tools Panel */}
      {showTools && (
        <div className="p-4 bg-gray-800 border-b border-gray-700 max-h-64 overflow-y-auto">
          <h3 className="font-semibold mb-2">Available Tools</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
            {tools.map(tool => (
              <div
                key={tool.name}
                className="p-2 bg-gray-700 rounded text-sm"
              >
                <div className="font-medium text-green-400">{tool.name}</div>
                <div className="text-xs text-gray-400">{tool.description}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 && (
          <div className="text-center text-gray-500 mt-20">
            <div className="w-16 h-16 bg-gray-800 rounded-full flex items-center justify-center mx-auto mb-4">
              <span className="text-3xl">🔍</span>
            </div>
            <h2 className="text-xl font-semibold mb-2">Ask about NIM containers</h2>
            <p className="text-sm max-w-md mx-auto">
              Try: "Check A100 compatibility for nvcr.io/nim/meta/llama3:latest"
              or "Compare v1.0 to v1.1"
            </p>
          </div>
        )}

        {messages.map((msg, i) => (
          <div
            key={i}
            className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-3xl rounded-lg p-4 ${
                msg.role === 'user'
                  ? 'bg-green-600'
                  : msg.role === 'error'
                  ? 'bg-red-900/50 border border-red-700'
                  : 'bg-gray-800'
              }`}
            >
              {msg.role === 'assistant' && msg.meta && (
                <div className="flex items-center gap-3 mb-2 pb-2 border-b border-gray-700 text-sm">
                  <span className={`flex items-center gap-1 ${getRiskColor(msg.meta.riskLevel)}`}>
                    {getRiskIcon(msg.meta.riskLevel)}
                    {msg.meta.riskLevel?.toUpperCase()}
                  </span>
                  <span className="text-gray-400">Score: {msg.meta.riskScore}/100</span>
                  <span className="text-gray-400">Facts: {msg.meta.factsCount}</span>
                </div>
              )}
              <div className="markdown">
                <ReactMarkdown>{msg.content}</ReactMarkdown>
              </div>
            </div>
          </div>
        ))}

        {loading && (
          <div className="flex justify-start">
            <div className="bg-gray-800 rounded-lg p-4 flex items-center gap-2">
              <Loader2 className="w-5 h-5 animate-spin" />
              <span>Analyzing...</span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="p-4 border-t border-gray-800">
        <div className="flex gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
            placeholder="Ask about NIM containers..."
            className="flex-1 bg-gray-800 border border-gray-700 rounded-lg px-4 py-3 focus:outline-none focus:border-green-500 transition"
            disabled={loading}
          />
          <button
            onClick={sendMessage}
            disabled={loading || !input.trim()}
            className="px-4 py-3 bg-green-600 hover:bg-green-700 disabled:bg-gray-700 disabled:cursor-not-allowed rounded-lg transition"
          >
            <Send className="w-5 h-5" />
          </button>
        </div>
        <p className="text-xs text-gray-500 mt-2 text-center">
          Provider: {provider} • {tools.length} tools available
        </p>
      </div>
    </div>
  )
}

export default App

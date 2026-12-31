import React from 'react'

export function StatCard({ title, value, subtitle, icon: Icon, accent = 'eco' }) {
  const accentMap = {
    eco: 'bg-eco-50 text-eco-700 border-eco-100',
    sky: 'bg-sky-50 text-sky-700 border-sky-100',
    amber: 'bg-amber-50 text-amber-700 border-amber-100',
    slate: 'bg-slate-100 text-slate-700 border-slate-200',
    teal: 'bg-teal-50 text-teal-700 border-teal-100',
    violet: 'bg-violet-50 text-violet-700 border-violet-100',
    rose: 'bg-rose-50 text-rose-700 border-rose-100',
  }

  return (
    <div className="card p-5 flex items-start justify-between hover:shadow-md transition-shadow">
      <div className="min-w-0">
        <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{title}</p>
        <p className="mt-1.5 text-2xl font-bold text-slate-900 truncate">{value}</p>
        {subtitle && <p className="mt-1 text-xs text-slate-500">{subtitle}</p>}
      </div>
      {Icon && (
        <div className={`p-2.5 rounded-xl border shrink-0 ${accentMap[accent] || accentMap.eco}`}>
          <Icon className="w-5 h-5" />
        </div>
      )}
    </div>
  )
}

export function StatusBadge({ value }) {
  const v = (value || '').toLowerCase()
  let classes = 'bg-slate-100 text-slate-700'
  if (['recycled', 'composted', 'completed', 'processed', 'active', 'low waste zone'].includes(v)) {
    classes = 'bg-eco-100 text-eco-800'
  } else if (['pending', 'under sorting', 'in transit', 'medium waste zone', 'standard priority'].includes(v)) {
    classes = 'bg-amber-100 text-amber-800'
  } else if (['collected', 'sorted', 'routine batch'].includes(v)) {
    classes = 'bg-sky-100 text-sky-800'
  } else if (['disposed', 'failed', 'high waste zone', 'high priority'].includes(v)) {
    classes = 'bg-rose-100 text-rose-800'
  }
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${classes}`}>
      {value}
    </span>
  )
}

export function CategoryBadge({ category }) {
  const colorMap = {
    Organic: 'bg-green-100 text-green-800',
    Plastic: 'bg-sky-100 text-sky-800',
    Paper: 'bg-amber-100 text-amber-800',
    Metal: 'bg-slate-200 text-slate-800',
    Glass: 'bg-teal-100 text-teal-800',
    Electronic: 'bg-violet-100 text-violet-800',
    'General Waste': 'bg-gray-100 text-gray-700',
  }
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
        colorMap[category] || 'bg-slate-100 text-slate-700'
      }`}
    >
      {category}
    </span>
  )
}

/**
 * Clean Markdown renderer supporting headings, paragraphs, bold/italic/code,
 * bullet & numbered lists, blockquotes, horizontal rules, and proper HTML tables.
 */
export function SimpleMarkdown({ content }) {
  if (!content) return null
  const lines = content.split('\n')
  const blocks = []

  let i = 0
  while (i < lines.length) {
    const raw = lines[i]
    const trimmed = raw.trim()

    // Group consecutive Markdown table lines into one HTML table
    if (trimmed.startsWith('|') && trimmed.endsWith('|')) {
      const tableLines = []
      while (i < lines.length && lines[i].trim().startsWith('|')) {
        tableLines.push(lines[i].trim())
        i += 1
      }
      blocks.push({ type: 'table', lines: tableLines })
      continue
    }

    blocks.push({ type: 'line', text: trimmed })
    i += 1
  }

  return (
    <div className="space-y-2 text-sm text-slate-700 leading-relaxed">
      {blocks.map((block, idx) => {
        if (block.type === 'table') {
          const rows = block.lines
            .map((l) =>
              l
                .replace(/^\|/, '')
                .replace(/\|$/, '')
                .split('|')
                .map((c) => c.trim())
            )
            .filter((cells) => !cells.every((c) => /^:?-{2,}:?$/.test(c)))

          if (rows.length === 0) return null
          const header = rows[0]
          const body = rows.slice(1)
          return (
            <div key={idx} className="overflow-x-auto my-3 rounded-lg border border-slate-200">
              <table className="w-full text-xs text-left">
                <thead className="bg-eco-50/70 text-slate-700 uppercase">
                  <tr>
                    {header.map((h, hi) => (
                      <th key={hi} className="px-3 py-2 font-semibold border-b border-slate-200 whitespace-nowrap">
                        {renderInline(h)}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {body.map((r, ri) => (
                    <tr key={ri} className="hover:bg-slate-50">
                      {r.map((cell, ci) => (
                        <td key={ci} className="px-3 py-2 text-slate-700 whitespace-nowrap">
                          {renderInline(cell)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        }

        const line = block.text
        if (!line) return <div key={idx} className="h-1" />
        if (line === '---') return <hr key={idx} className="border-slate-200 my-3" />
        if (line.startsWith('# ')) {
          return (
            <h1 key={idx} className="text-xl font-bold text-eco-900 pt-1">
              {renderInline(line.slice(2))}
            </h1>
          )
        }
        if (line.startsWith('## ')) {
          return (
            <h2 key={idx} className="text-base font-bold text-eco-800 pt-3 border-b border-slate-100 pb-1">
              {renderInline(line.slice(3))}
            </h2>
          )
        }
        if (line.startsWith('### ')) {
          return (
            <h3 key={idx} className="text-sm font-semibold text-slate-800 pt-2">
              {renderInline(line.slice(4))}
            </h3>
          )
        }
        if (line.startsWith('> ')) {
          return (
            <blockquote
              key={idx}
              className="border-l-4 border-eco-400 bg-eco-50/60 px-3 py-2 rounded-r text-xs text-slate-600 italic"
            >
              {renderInline(line.slice(2))}
            </blockquote>
          )
        }
        if (line.startsWith('- ') || line.startsWith('* ')) {
          return (
            <div key={idx} className="flex gap-2 pl-2">
              <span className="text-eco-600 font-bold">•</span>
              <span>{renderInline(line.slice(2))}</span>
            </div>
          )
        }
        if (/^\d+\.\s/.test(line)) {
          const match = line.match(/^(\d+\.)\s(.*)$/)
          return (
            <div key={idx} className="flex gap-2 pl-2">
              <span className="text-eco-700 font-semibold">{match[1]}</span>
              <span>{renderInline(match[2])}</span>
            </div>
          )
        }
        return <p key={idx}>{renderInline(line)}</p>
      })}
    </div>
  )
}

function renderInline(text) {
  const parts = text.split(/(\*\*.*?\*\*|`.*?`|\*.*?\*)/g)
  return parts.map((part, i) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return (
        <strong key={i} className="font-semibold text-slate-900">
          {part.slice(2, -2)}
        </strong>
      )
    }
    if (part.startsWith('`') && part.endsWith('`')) {
      return (
        <code key={i} className="px-1.5 py-0.5 bg-slate-100 rounded text-xs font-mono text-eco-800">
          {part.slice(1, -1)}
        </code>
      )
    }
    if (part.startsWith('*') && part.endsWith('*') && part.length > 2) {
      return (
        <em key={i} className="italic text-slate-600">
          {part.slice(1, -1)}
        </em>
      )
    }
    return <React.Fragment key={i}>{part}</React.Fragment>
  })
}

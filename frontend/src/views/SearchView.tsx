import React, { useState, useEffect, useRef } from "react"
import { Search, BookOpen, Hash, Copy, Check, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent } from "@/components/ui/card"
import { EmptyState } from "@/components/ui/EmptyState"
import { pyApi } from "@/lib/bridge"
import { onEnterSubmit } from "@/lib/keyboard"
import { toast } from "sonner"

interface SearchViewProps {
  library: any[]
  onOpenDocReader: (domain: string, sourceUrl?: string) => void
}

const SAMPLE_QUERIES = [
  "Authentication",
  "API endpoints",
  "Configuration options",
  "Installation setup",
  "Rate limits & quotas",
  "Error handling",
  "Webhooks",
  "CLI reference"
]

export const SearchView: React.FC<SearchViewProps> = ({ library, onOpenDocReader }) => {
  const [query, setQuery] = useState<string>("")
  const [selectedDomain, setSelectedDomain] = useState<string>("all")
  const [results, setResults] = useState<any[]>([])
  const [searching, setSearching] = useState<boolean>(false)
  const [hasSearched, setHasSearched] = useState<boolean>(false)
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null)
  const [searchError, setSearchError] = useState<string | null>(null)
  const request = useRef(0)
  const copiedTimer = useRef<ReturnType<typeof setTimeout> | undefined>()
  useEffect(() => () => { ++request.current; clearTimeout(copiedTimer.current) }, [])

  const handleSearch = async (overrideQuery?: string) => {
    const q = (overrideQuery ?? query).trim()
    if (!q) return
    const id = ++request.current
    setSearching(true)
    setHasSearched(true)
    setSearchError(null)
    setResults([])
    try {
      const domainFilter = selectedDomain === "all" ? undefined : selectedDomain
      const hits = await pyApi.searchDocs(q, domainFilter)
      if (id === request.current) setResults(hits || [])
    } catch (err: any) {
      if (id === request.current) setSearchError(err.message || "Search unavailable")
    } finally {
      if (id === request.current) setSearching(false)
    }
  }

  const handleCopySnippet = async (snippet: string, idx: number) => {
    const id = request.current
    try {
      await navigator.clipboard.writeText(snippet)
      if (id !== request.current) return
      setCopiedIndex(idx)
      clearTimeout(copiedTimer.current)
      copiedTimer.current = setTimeout(() => setCopiedIndex(null), 1800)
      toast.success("Copied search snippet")
    } catch { toast.error("Clipboard access failed") }
  }
  const invalidate = () => {
    ++request.current
    setSearching(false)
    setResults([])
    setHasSearched(false)
    setSearchError(null)
    setCopiedIndex(null)
    clearTimeout(copiedTimer.current)
  }

  // Highlight search terms inside snippet text
  const highlightSnippet = (text: string, highlight: string) => {
    if (!highlight.trim()) return text
    const parts = text.split(new RegExp(`(${highlight.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'gi'))
    return parts.map((part, i) => 
      part.toLowerCase() === highlight.toLowerCase() ? (
        <mark key={i} className="bg-primary/30 text-foreground font-semibold px-0.5 rounded-none">
          {part}
        </mark>
      ) : part
    )
  }

  return (
    <div className="flex-1 overflow-y-auto p-4 sm:p-7 max-w-5xl mx-auto w-full space-y-6 animate-in fade-in-50 duration-300">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2.5">
          <h1 className="text-3xl font-semibold tracking-tight text-foreground flex items-center gap-2">
            <Search className="h-6 w-6 text-primary" strokeWidth={1.5} />
            <span>Search Studio</span>
          </h1>
          <Badge variant="secondary" className="font-mono text-xs border border-border bg-muted/60">
            SQLite FTS5 &amp; BM25
          </Badge>
        </div>
        <p className="text-sm text-muted-foreground mt-1">
          Search across headers, code blocks, endpoints, and full markdown text with BM25 keyword relevance ranking.
        </p>
      </div>

      {/* Search Input Bar */}
      <Card className="sheet-card border-border/70">
        <CardContent className="p-5 space-y-3.5">
          <div className="flex flex-col sm:flex-row gap-3">
            <div className="relative flex-1">
              <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" strokeWidth={1.5} />
              <Input
                placeholder="Query keyword, function name, API endpoint, or topic..."
                value={query}
                aria-label="Search documentation"
                onChange={(e) => { invalidate(); setQuery(e.target.value) }}
                onKeyDown={(e) => onEnterSubmit(e, handleSearch)}
                className="pl-10 pr-9 h-11 text-sm bg-background/80 font-mono focus-visible:ring-2 focus-visible:ring-primary/40"
              />
              {query && (
                <button
                  onClick={() => {
                    invalidate()
                    setQuery("")
                  }}
                  aria-label="Clear search query"
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                >
                  <X className="h-4 w-4" strokeWidth={1.5} />
                </button>
              )}
            </div>

            <select
              value={selectedDomain}
              aria-label="Search scope"
              onChange={(e) => { invalidate(); setSelectedDomain(e.target.value) }}
              className="h-11 border border-border bg-background/80 px-3 text-xs text-foreground outline-none focus:ring-2 focus:ring-primary/40 font-mono"
            >
              <option value="all">All Documentation Domains ({library.length})</option>
              {library.map((item) => (
                <option key={item.domain} value={item.domain}>
                  {item.domain} ({item.pages || item.pages_count || 0} p)
                </option>
              ))}
            </select>

            <Button
              onClick={() => handleSearch()}
              disabled={searching || !query.trim()}
              className="h-11 px-7 font-semibold bg-primary text-primary-foreground hover:bg-primary/90 interactive-scale"
            >
              {searching ? "Searching..." : "Search"}
            </Button>
          </div>

          {/* Sample Query Suggestions */}
          <div className="flex items-center gap-1.5 flex-wrap pt-1 text-xs">
            <span className="text-muted-foreground text-xs font-mono mr-1">Try:</span>
            {SAMPLE_QUERIES.map((sq) => (
              <button
                key={sq}
                onClick={() => {
                  setQuery(sq)
                  handleSearch(sq)
                }}
                className="text-xs px-2.5 py-0.5 border border-border/60 bg-muted/30 text-muted-foreground hover:text-foreground hover:border-primary/40 transition-colors font-mono"
              >
                {sq}
              </button>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Results */}
      {searching ? (
        <div className="flex h-48 items-center justify-center text-sm text-muted-foreground font-mono">
          Querying full-text search index...
        </div>
      ) : searchError ? (
        <p role="alert" className="rounded-md border border-destructive/30 p-4 text-sm text-destructive">{searchError}</p>
      ) : hasSearched && results.length === 0 ? (
        <EmptyState
          title="No matches found"
          description={`No matches found for "${query}". Try a different keyword or search across all domains.`}
        />
      ) : results.length > 0 ? (
        <div className="space-y-3.5 animate-in fade-in-50 duration-300">
          <div className="flex items-center justify-between text-xs text-muted-foreground font-mono px-1">
            <span className="tabular-nums">Found {results.length} matching section{results.length === 1 ? "" : "s"}</span>
            <span>Ranked by BM25 relevance</span>
          </div>

          <div className="flex flex-col gap-3">
            {results.map((r, idx) => (
              <Card key={idx} className="sheet-card p-4 hover:border-primary/50 transition-colors">
                <div className="flex items-start justify-between gap-4">
                  <div className="space-y-2 overflow-hidden flex-1">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-sm font-semibold text-foreground truncate font-mono">{r.title || r.domain}</span>
                      {r.section_heading && (
                        <Badge variant="outline" className="text-xs font-mono py-0 h-4 border-primary/30 text-primary bg-primary/5">
                          <Hash className="h-3 w-3 mr-0.5" strokeWidth={1.5} />
                          {r.section_heading}
                        </Badge>
                      )}
                      <Badge variant="outline" className="text-xs font-mono py-0 h-4 border-border text-muted-foreground">
                        {r.domain}
                      </Badge>
                      {r.rank !== undefined && (
                        <Badge variant="secondary" className="text-xs font-mono tabular-nums py-0 h-4 bg-muted/60 text-muted-foreground">
                          score: {r.rank}
                        </Badge>
                      )}
                    </div>

                    {r.url && <p className="break-all font-mono text-xs text-muted-foreground">{r.url}</p>}
                    {r.snippet && (
                      <p className="text-xs text-muted-foreground font-mono leading-relaxed line-clamp-3 bg-muted/30 p-2.5 border border-border/40 select-text">
                        {highlightSnippet(r.snippet, query)}
                      </p>
                    )}
                  </div>

                  <div className="flex flex-col gap-1.5 shrink-0">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => onOpenDocReader(r.domain, r.url)}
                      className="h-8 text-xs text-primary border-primary/30 hover:bg-primary/10 interactive-scale"
                    >
                      <BookOpen className="h-3.5 w-3.5 mr-1.5" strokeWidth={1.5} />
                      Read
                    </Button>

                    {r.snippet && (
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleCopySnippet(r.snippet, idx)}
                        className="h-7 text-xs px-2 text-muted-foreground hover:text-foreground"
                        title="Copy text snippet"
                      >
                        {copiedIndex === idx ? (
                          <Check className="h-3 w-3 text-success mr-1" strokeWidth={1.5} />
                        ) : (
                          <Copy className="h-3 w-3 mr-1" strokeWidth={1.5} />
                        )}
                        <span>{copiedIndex === idx ? "Copied" : "Copy"}</span>
                      </Button>
                    )}
                  </div>
                </div>
              </Card>
            ))}
          </div>
        </div>
      ) : null}
    </div>
  )
}

import React, { useEffect, useRef, useState, useMemo } from "react"
import {
  Copy,
  Check,
  Download,

  Search,
  List,
  ChevronRight,
  Sparkles,

  Code,
  BookOpen,
  Maximize2,
  Minimize2
} from "lucide-react"
import { initMermaid, loadMermaid } from "@/lib/mermaid"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import { toast } from "sonner"

interface MarkdownViewerProps {
  content: string
  title?: string
  domain?: string
  theme?: "dark" | "light"
  onClose?: () => void
  onExportPdf?: () => void
}

interface TocItem {
  id: string
  text: string
  level: number
}

function isSafeHref(rawUrl: string): boolean {
  const trimmed = rawUrl.trim()
  if (!trimmed) return false
  if (
    trimmed.startsWith("#") ||
    trimmed.startsWith("/") ||
    trimmed.startsWith("./") ||
    trimmed.startsWith("../")
  ) {
    return true
  }
  try {
    const parsed = new URL(trimmed, "https://docharvest.invalid")
    return parsed.protocol === "http:" || parsed.protocol === "https:" || parsed.protocol === "mailto:"
  } catch {
    return false
  }
}

function renderInlineMarkdown(text: string, keyPrefix: string, depth = 0): React.ReactNode {
  if (!text || depth > 4) return text

  const nodes: React.ReactNode[] = []
  let pos = 0
  let plainStart = 0
  let tokenIdx = 0

  const flushPlain = (end: number) => {
    if (end > plainStart) {
      nodes.push(text.slice(plainStart, end))
    }
  }

  while (pos < text.length) {
    const ch = text[pos]

    if (ch === "\\" && pos + 1 < text.length && "*_`[]\\".includes(text[pos + 1])) {
      flushPlain(pos)
      nodes.push(text[pos + 1])
      pos += 2
      plainStart = pos
      continue
    }

    if (ch === "`") {
      const close = text.indexOf("`", pos + 1)
      if (close > pos + 1) {
        flushPlain(pos)
        nodes.push(
          <code
            key={`${keyPrefix}-c-${tokenIdx++}`}
            className="rounded bg-muted px-1 py-0.5 font-mono text-[0.9em] text-foreground"
          >
            {text.slice(pos + 1, close)}
          </code>
        )
        pos = close + 1
        plainStart = pos
        continue
      }
    }

    if (ch === "[") {
      const mid = text.indexOf("](", pos + 1)
      if (mid > pos + 1) {
        const label = text.slice(pos + 1, mid)
        if (!label.includes("[") && !label.includes("\n")) {
          let parenDepth = 1
          let j = mid + 2
          while (j < text.length && parenDepth > 0) {
            if (text[j] === "(") parenDepth += 1
            else if (text[j] === ")") parenDepth -= 1
            if (parenDepth === 0) break
            j += 1
          }
          if (parenDepth === 0) {
            const href = text.slice(mid + 2, j).trim()
            if (isSafeHref(href)) {
              flushPlain(pos)
              const linkKey = `${keyPrefix}-a-${tokenIdx++}`
              nodes.push(
                <a
                  key={linkKey}
                  href={href}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-primary underline underline-offset-2 hover:text-primary/80"
                >
                  {renderInlineMarkdown(label, linkKey, depth + 1)}
                </a>
              )
              pos = j + 1
              plainStart = pos
              continue
            }
          }
        }
      }
    }

    const pair = text.slice(pos, pos + 2)
    if (
      pair === "**" ||
      (pair === "__" && (pos === 0 || !/\w/.test(text[pos - 1])))
    ) {
      const close = text.indexOf(pair, pos + 2)
      if (
        close > pos + 2 &&
        (pair === "**" || close + 2 >= text.length || !/\w/.test(text[close + 2]))
      ) {
        flushPlain(pos)
        const boldKey = `${keyPrefix}-b-${tokenIdx++}`
        nodes.push(
          <strong key={boldKey} className="font-semibold text-foreground">
            {renderInlineMarkdown(text.slice(pos + 2, close), boldKey, depth + 1)}
          </strong>
        )
        pos = close + 2
        plainStart = pos
        continue
      }
    }

    if (
      ch === "*" &&
      text[pos + 1] !== "*" &&
      text[pos + 1] !== " " &&
      pos + 1 < text.length
    ) {
      let close = text.indexOf("*", pos + 1)
      while (close !== -1) {
        if (text[close - 1] !== " " && text[close + 1] !== "*") break
        close = text.indexOf("*", close + 1)
      }
      if (close > pos + 1) {
        flushPlain(pos)
        const emKey = `${keyPrefix}-i-${tokenIdx++}`
        nodes.push(
          <em key={emKey} className="italic">
            {renderInlineMarkdown(text.slice(pos + 1, close), emKey, depth + 1)}
          </em>
        )
        pos = close + 1
        plainStart = pos
        continue
      }
    }

    if (
      ch === "_" &&
      (pos === 0 || !/\w/.test(text[pos - 1])) &&
      text[pos + 1] !== "_" &&
      text[pos + 1] !== " " &&
      pos + 1 < text.length
    ) {
      let close = text.indexOf("_", pos + 1)
      while (close !== -1) {
        if (
          text[close - 1] !== " " &&
          text[close + 1] !== "_" &&
          (close + 1 >= text.length || !/\w/.test(text[close + 1]))
        ) {
          break
        }
        close = text.indexOf("_", close + 1)
      }
      if (close > pos + 1) {
        flushPlain(pos)
        const emKey = `${keyPrefix}-u-${tokenIdx++}`
        nodes.push(
          <em key={emKey} className="italic">
            {renderInlineMarkdown(text.slice(pos + 1, close), emKey, depth + 1)}
          </em>
        )
        pos = close + 1
        plainStart = pos
        continue
      }
    }

    pos += 1
  }

  flushPlain(text.length)
  return nodes.length === 1 && typeof nodes[0] === "string" ? nodes[0] : nodes
}

export const MarkdownViewer: React.FC<MarkdownViewerProps> = ({
  content,
  title,
  domain,
  theme,
  onClose,
  onExportPdf
}) => {
  const [copied, setCopied] = useState<boolean>(false)
  const [searchQuery, setSearchQuery] = useState<string>("")
  const [activeHeadingId, setActiveHeadingId] = useState<string>("")
  const [showToc, setShowToc] = useState<boolean>(true)
  const [isFullscreen, setIsFullscreen] = useState<boolean>(false)

  const contentRef = useRef<HTMLDivElement>(null)

  // Effective theme: explicit prop wins; otherwise read the class App.tsx
  // toggles on <html>. Re-rendering diagrams is keyed on this value.
  const resolvedTheme: "dark" | "light" =
    theme ?? (document.documentElement.classList.contains("dark") ? "dark" : "light")

  // Metrics computation
  const stats = useMemo(() => {
    const words = content.trim().split(/\s+/).filter(Boolean).length
    const chars = content.length
    const readingTimeMin = Math.max(1, Math.ceil(words / 200))
    let codeBlocks = 0
    let inFence = false
    let fenceChar = ""
    let fenceLen = 0
    for (const line of content.split("\n")) {
      const trimmed = line.trim()
      if (!inFence) {
        const openMatch = trimmed.match(/^(`{3,}|~{3,})(.*)$/)
        if (openMatch && !(openMatch[1][0] === "`" && openMatch[2].includes("`"))) {
          inFence = true
          fenceChar = openMatch[1][0]
          fenceLen = openMatch[1].length
          codeBlocks += 1
        }
      } else {
        const closeMatch = trimmed.match(/^(`{3,}|~{3,})\s*$/)
        if (closeMatch && closeMatch[1][0] === fenceChar && closeMatch[1].length >= fenceLen) {
          inFence = false
          fenceChar = ""
          fenceLen = 0
        }
      }
    }
    return { words, chars, readingTimeMin, codeBlocks }
  }, [content])

  // Extract Table of Contents — skip fenced code blocks (``` and ~~~) so a
  // "# comment" inside a sample never becomes a TOC entry.
  const toc: TocItem[] = useMemo(() => {
    const items: TocItem[] = []
    const lines = content.split("\n")
    let inFence = false
    let fenceChar = ""
    let fenceLen = 0
    lines.forEach((line, idx) => {
      const trimmed = line.trim()
      const fenceMatch = trimmed.match(/^(`{3,}|~{3,})/)
      if (fenceMatch) {
        const marker = fenceMatch[1]
        if (!inFence) {
          inFence = true
          fenceChar = marker[0]
          fenceLen = marker.length
        } else if (marker[0] === fenceChar && marker.length >= fenceLen) {
          inFence = false
          fenceChar = ""
          fenceLen = 0
        }
        return
      }
      if (inFence) return

      const match = line.match(/^(#{1,4})\s+(.+)$/)
      if (match) {
        const level = match[1].length
        const rawText = match[2].trim()
        const text = rawText.replace(/[*_`#]/g, "")
        const id = `heading-${idx}-${text.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`
        items.push({ id, text, level })
      }
    })
    return items
  }, [content])

  // Render Mermaid diagrams whenever the content or the theme changes. Every
  // block is reset to its raw source first, so a theme switch always regenerates
  // the SVGs with the active palette and never leaves stale dark SVGs behind.
  useEffect(() => {
    if (!contentRef.current) return

    const mermaidBlocks = contentRef.current.querySelectorAll("pre.mermaid-block")
    mermaidBlocks.forEach((el) => {
      const code = el.getAttribute("data-code") || ""
      el.classList.remove("mermaid-rendered")
      if (code) el.textContent = code
    })
    if (mermaidBlocks.length === 0) return

    let cancelled = false
    void (async () => {
      const mermaid = await loadMermaid()
      if (cancelled) return
      initMermaid(resolvedTheme)
      mermaidBlocks.forEach((el, index) => {
        const code = el.getAttribute("data-code") || el.textContent || ""
        if (!code) return
        void (async () => {
          try {
            const id = `mermaid-svg-${Date.now()}-${index}`
            const { svg } = await mermaid.render(id, code)
            if (cancelled) return
            el.innerHTML = svg
            el.classList.add("mermaid-rendered")
          } catch (err) {
            console.warn("Mermaid rendering error:", err)
          }
        })()
      })
    })()

    return () => {
      cancelled = true
    }
  }, [content, resolvedTheme])

  // Scrollspy observer for active heading
  useEffect(() => {
    const handleScroll = () => {
      if (!contentRef.current) return
      const headings = contentRef.current.querySelectorAll("[data-heading-id]")
      let currentId = ""
      const scrollPos = contentRef.current.scrollTop + 100

      headings.forEach((h) => {
        const top = (h as HTMLElement).offsetTop
        if (top <= scrollPos) {
          currentId = h.getAttribute("data-heading-id") || ""
        }
      })
      if (currentId) setActiveHeadingId(currentId)
    }

    const container = contentRef.current
    if (container) {
      container.addEventListener("scroll", handleScroll, { passive: true })
      return () => container.removeEventListener("scroll", handleScroll)
    }
  }, [])

  const handleCopyMarkdown = () => {
    navigator.clipboard.writeText(content)
    setCopied(true)
    toast.success("Markdown copied to clipboard!")
    setTimeout(() => setCopied(false), 2000)
  }

  const handleScrollToHeading = (id: string) => {
    if (!contentRef.current) return
    const el = contentRef.current.querySelector(`[data-heading-id="${id}"]`)
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "start" })
      setActiveHeadingId(id)
    }
  }

  // Simple, robust Markdown renderer using safe React nodes (zero dangerouslySetInnerHTML)
  const renderFormattedContent = () => {
    const lines = content.split("\n")
    const elements: React.ReactNode[] = []
    let inCodeBlock = false
    let fenceChar = ""
    let fenceLen = 0
    let codeLanguage = ""
    let codeBuffer: string[] = []
    let listType: "ul" | "ol" | null = null
    let listItems: React.ReactNode[] = []
    let listKey = 0

    const flushCodeBlock = (keySuffix: string) => {
      const codeText = codeBuffer.join("\n")
      const isMermaid = codeLanguage.toLowerCase() === "mermaid"

      if (isMermaid) {
        elements.push(
          <div key={`mermaid-${keySuffix}-${resolvedTheme}`} className="my-6 rounded-xl border border-border bg-background/80 p-4 shadow-sm">
            <div className="flex items-center justify-between border-b border-border/50 pb-2 mb-3 text-xs text-muted-foreground font-mono">
              <span className="flex items-center gap-1.5 text-muted-foreground">
                <Sparkles className="h-3.5 w-3.5" /> Mermaid Architecture Diagram
              </span>
            </div>
            <pre
              className="mermaid-block overflow-x-auto text-center font-sans"
              data-code={codeText}
            >
              {codeText}
            </pre>
          </div>
        )
      } else {
        elements.push(
          <div key={`code-${keySuffix}`} className="group relative my-5 rounded-xl border border-border/60 bg-muted text-foreground shadow-md">
            <div className="flex items-center justify-between border-b border-border px-4 py-2 text-xs font-mono text-muted-foreground">
              <span className="flex items-center gap-1.5">
                <Code className="h-3.5 w-3.5 text-muted-foreground" />
                {codeLanguage || "text"}
              </span>
              <button
                onClick={() => {
                  navigator.clipboard.writeText(codeText)
                  toast.success("Code snippet copied!")
                }}
                className="flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground transition-colors"
              >
                <Copy className="h-3 w-3" /> Copy
              </button>
            </div>
            <pre className="overflow-x-auto p-4 font-mono text-xs leading-relaxed">
              <code>{codeText}</code>
            </pre>
          </div>
        )
      }
      inCodeBlock = false
      fenceChar = ""
      fenceLen = 0
      codeLanguage = ""
      codeBuffer = []
    }

    const flushList = () => {
      if (!listType || listItems.length === 0) return
      if (listType === "ul") {
        elements.push(
          <ul key={`ul-${listKey++}`} className="my-2 ml-5 list-disc space-y-1 text-xs leading-relaxed text-foreground/90">
            {listItems}
          </ul>
        )
      } else {
        elements.push(
          <ol key={`ol-${listKey++}`} className="my-2 ml-5 list-decimal space-y-1 text-xs leading-relaxed text-foreground/90">
            {listItems}
          </ol>
        )
      }
      listType = null
      listItems = []
    }

    lines.forEach((line, index) => {
      const trimmed = line.trim()

      // Code block start/end (supports ``` and ~~~ fences)
      if (!inCodeBlock) {
        const openMatch = trimmed.match(/^(`{3,}|~{3,})(.*)$/)
        if (openMatch && !(openMatch[1][0] === "`" && openMatch[2].includes("`"))) {
          flushList()
          inCodeBlock = true
          fenceChar = openMatch[1][0]
          fenceLen = openMatch[1].length
          codeLanguage = openMatch[2].trim()
          codeBuffer = []
          return
        }
      } else {
        const closeMatch = trimmed.match(/^(`{3,}|~{3,})\s*$/)
        if (closeMatch && closeMatch[1][0] === fenceChar && closeMatch[1].length >= fenceLen) {
          flushCodeBlock(String(index))
          return
        }
        codeBuffer.push(line)
        return
      }

      // Headings
      const headingMatch = line.match(/^(#{1,6})\s+(.+)$/)
      if (headingMatch) {
        flushList()
        const level = headingMatch[1].length
        const rawText = headingMatch[2].trim()
        const cleanText = rawText.replace(/[*_`#]/g, "")
        const headingId = `heading-${index}-${cleanText.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`
        const renderedHeading = renderInlineMarkdown(rawText, `h-${index}`)

        const isMatch = searchQuery && cleanText.toLowerCase().includes(searchQuery.toLowerCase())

        if (level === 1) {
          elements.push(
            <h1
              key={`h1-${index}`}
              data-heading-id={headingId}
              className={`mt-8 mb-4 text-2xl font-bold tracking-tight text-foreground border-b border-border/50 pb-2 ${
                isMatch ? "bg-primary/20 px-2 rounded" : ""
              }`}
            >
              {renderedHeading}
            </h1>
          )
        } else if (level === 2) {
          elements.push(
            <h2
              key={`h2-${index}`}
              data-heading-id={headingId}
              className={`mt-6 mb-3 text-xl font-semibold tracking-tight text-foreground ${
                isMatch ? "bg-primary/20 px-2 rounded" : ""
              }`}
            >
              {renderedHeading}
            </h2>
          )
        } else if (level === 3) {
          elements.push(
            <h3
              key={`h3-${index}`}
              data-heading-id={headingId}
              className={`mt-4 mb-2 text-base font-semibold text-foreground/90 ${
                isMatch ? "bg-primary/20 px-2 rounded" : ""
              }`}
            >
              {renderedHeading}
            </h3>
          )
        } else {
          elements.push(
            <h4
              key={`h4-${index}`}
              data-heading-id={headingId}
              className={`mt-3 mb-1 text-sm font-semibold text-foreground/80 ${
                isMatch ? "bg-primary/20 px-2 rounded" : ""
              }`}
            >
              {renderedHeading}
            </h4>
          )
        }
        return
      }

      // Horizontal rules (checked before bullet lists so `---` / `***` never collide)
      if (trimmed.match(/^(-{3,}|\*{3,}|_{3,})$/)) {
        flushList()
        elements.push(<hr key={`hr-${index}`} className="my-6 border-border/60" />)
        return
      }

      // Bullet lists
      const ulMatch = line.match(/^\s*[-*+]\s+(.+)$/)
      if (ulMatch) {
        if (listType && listType !== "ul") flushList()
        listType = "ul"
        listItems.push(
          <li key={`li-${index}`}>
            {renderInlineMarkdown(ulMatch[1], `li-${index}`)}
          </li>
        )
        return
      }

      // Numbered lists
      const olMatch = line.match(/^\s*\d+\.\s+(.+)$/)
      if (olMatch) {
        if (listType && listType !== "ol") flushList()
        listType = "ol"
        listItems.push(
          <li key={`nli-${index}`}>
            {renderInlineMarkdown(olMatch[1], `nli-${index}`)}
          </li>
        )
        return
      }

      // Any non-list line closes an active list
      flushList()

      // Blockquotes
      if (line.startsWith("> ")) {
        elements.push(
          <blockquote
            key={`bq-${index}`}
            className="my-3 border-l border-border pl-4 py-1 text-xs italic text-muted-foreground"
          >
            {renderInlineMarkdown(line.slice(2), `bq-${index}`)}
          </blockquote>
        )
        return
      }

      // Empty lines
      if (!trimmed) {
        elements.push(<div key={`sp-${index}`} className="h-2" />)
        return
      }

      // Standard paragraphs
      elements.push(
        <p key={`p-${index}`} className="my-2 text-xs leading-relaxed text-foreground/90">
          {renderInlineMarkdown(line, `p-${index}`)}
        </p>
      )
    })

    // Flush any unclosed list or fenced code block at EOF
    flushList()
    if (inCodeBlock) {
      flushCodeBlock("eof")
    }

    return elements
  }

  return (
    <div className={`flex flex-col h-full bg-background border border-border/80 rounded-xl overflow-hidden shadow-2xl ${
      isFullscreen ? "fixed inset-2 z-50 rounded-2xl" : "relative"
    }`}>
      {/* Header Bar */}
      <div className="flex items-center justify-between border-b border-border bg-card px-4 py-3">
        <div className="flex items-center gap-3 overflow-hidden">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/10 text-primary border border-primary/20">
            <BookOpen className="h-4 w-4" />
          </div>
          <div className="flex flex-col overflow-hidden">
            <div className="flex items-center gap-2">
              <span className="font-semibold text-sm truncate text-foreground font-mono">
                {title || domain || "Documentation Viewer"}
              </span>
              {domain && (
                <Badge variant="outline" className="text-xs font-mono border-primary/30 text-primary">
                  {domain}
                </Badge>
              )}
            </div>
            <div className="flex items-center gap-3 text-xs text-muted-foreground">
              <span>{stats.words.toLocaleString()} words</span>
              <span>•</span>
              <span>~{stats.readingTimeMin} min read</span>
              <span>•</span>
              <span>{stats.codeBlocks} code snippets</span>
            </div>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex items-center gap-2">
          {/* Quick Search */}
          <div className="relative w-48 hidden sm:block">
            <Search className="absolute left-2.5 top-2.5 h-3.5 w-3.5 text-muted-foreground" />
            <Input
              type="text"
              placeholder="Search content..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="h-8 pl-8 text-xs bg-background/50 border-border/60"
            />
          </div>

          <Button
            variant="outline"
            size="sm"
            onClick={() => setShowToc(!showToc)}
            className={`h-8 gap-1.5 text-xs ${showToc ? "bg-accent text-accent-foreground" : ""}`}
            title="Toggle Table of Contents"
          >
            <List className="h-3.5 w-3.5" />
            <span className="hidden md:inline">TOC</span>
          </Button>

          <Button
            variant="outline"
            size="sm"
            onClick={handleCopyMarkdown}
            className="h-8 gap-1.5 text-xs"
            title="Copy Raw Markdown"
          >
            {copied ? <Check className="h-3.5 w-3.5 text-success" /> : <Copy className="h-3.5 w-3.5" />}
            <span className="hidden md:inline">{copied ? "Copied" : "Copy MD"}</span>
          </Button>

          {onExportPdf && (
            <Button
              variant="outline"
              size="sm"
              onClick={onExportPdf}
              className="h-8 gap-1.5 text-xs border-primary/30 text-primary hover:bg-primary/10"
              title="Export as Pure-Python PDF Handbook"
            >
              <Download className="h-3.5 w-3.5" />
              <span className="hidden md:inline">PDF</span>
            </Button>
          )}

          <Button
            variant="ghost"
            size="icon"
            onClick={() => setIsFullscreen(!isFullscreen)}
            className="h-8 w-8 text-muted-foreground hover:text-foreground"
            title={isFullscreen ? "Exit Fullscreen" : "Fullscreen View"}
          >
            {isFullscreen ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
          </Button>

          {onClose && (
            <Button
              variant="ghost"
              size="sm"
              onClick={onClose}
              className="h-8 text-xs text-muted-foreground hover:text-foreground"
            >
              Close
            </Button>
          )}
        </div>
      </div>

      {/* Split Workspace: TOC Sidebar + Content Body */}
      <div className="flex flex-1 overflow-hidden">
        {/* Dynamic Table of Contents Sidebar */}
        {showToc && toc.length > 0 && (
          <aside className="w-64 border-r border-border bg-card p-4 overflow-y-auto hidden sm:block select-none">
            <div className="flex items-center justify-between pb-3 mb-2 border-b border-border/50 text-xs font-semibold text-muted-foreground uppercase tracking-wider">
              <span>Table of Contents</span>
              <Badge variant="secondary" className="text-xs h-4 px-1.5">
                {toc.length}
              </Badge>
            </div>
            <nav className="space-y-1">
              {toc.map((item) => (
                <button
                  key={item.id}
                  onClick={() => handleScrollToHeading(item.id)}
                  className={`group flex w-full items-center gap-1.5 rounded-md px-2 py-1.5 text-left text-xs transition-colors ${
                    activeHeadingId === item.id
                      ? "bg-primary/10 text-primary font-medium border border-primary/20"
                      : "text-muted-foreground hover:bg-accent/60 hover:text-foreground"
                  } ${item.level === 2 ? "pl-4 text-xs" : item.level >= 3 ? "pl-6 text-xs" : "font-medium"}`}
                >
                  <ChevronRight className={`h-3 w-3 shrink-0 opacity-0 group-hover:opacity-100 ${
                    activeHeadingId === item.id ? "opacity-100 text-primary" : ""
                  }`} />
                  <span className="truncate">{item.text}</span>
                </button>
              ))}
            </nav>
          </aside>
        )}

        {/* Main Formatted Markdown Body */}
        <div
          ref={contentRef}
          className="flex-1 overflow-y-auto p-6 md:p-8 font-sans antialiased text-foreground selection:bg-primary/20 selection:text-muted-foreground dark:selection:text-muted-foreground"
        >
          <div className="max-w-4xl mx-auto">
            {renderFormattedContent()}
          </div>
        </div>
      </div>
    </div>
  )
}

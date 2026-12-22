import React, { useRef } from "react"
import * as Dialog from "@radix-ui/react-dialog"
import { APP_VERSION } from "@/lib/version"
import { 
  Sparkles, 
  Heart, 
  ExternalLink, 
  Github, 

  CheckCircle2, 
  X, 
  Cpu, 

  Terminal, 

  FileCode,
  ShieldCheck,
  Globe
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"

interface AboutModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  systemInfo?: {
    name?: string
    version?: string
    engine?: string
    author?: string
    python?: string
    platform?: string
    library_dir?: string
  }
}

export const AboutModal: React.FC<AboutModalProps> = ({
  open,
  onOpenChange,
  systemInfo
}) => {
  const returnFocus = useRef<HTMLElement | null>(null)

  const appVersion = systemInfo?.version || APP_VERSION
  const engineVersion = systemInfo?.engine || `DocHarvest Engine v${appVersion} (AST + FastMCP v2 + fpdf2)`
  const authorName = systemInfo?.author || "Rohan Shetty"

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-background/80 motion-safe:animate-in motion-safe:fade-in motion-safe:duration-200" />
        <Dialog.Content
          aria-modal="true"
          className="fixed left-1/2 top-1/2 z-50 max-h-[calc(100dvh-2rem)] w-[calc(100%-2rem)] max-w-xl -translate-x-1/2 -translate-y-1/2 overflow-y-auto rounded-2xl border border-border/80 bg-card p-6 shadow-2xl motion-safe:animate-in motion-safe:fade-in motion-safe:duration-200"
          onOpenAutoFocus={() => {
            returnFocus.current = document.activeElement instanceof HTMLElement ? document.activeElement : null
          }}
          onCloseAutoFocus={(event) => {
            event.preventDefault()
            const trigger = returnFocus.current
            if (trigger?.isConnected && trigger !== document.body && !trigger.closest('[role="dialog"]')) {
              trigger.focus()
            } else {
              document.getElementById("desktop-main")?.focus()
            }
          }}
        >
        {/* Ambient Top Glow */}
        <div className="absolute -top-24 -left-24 w-60 h-60 bg-primary/15 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute -top-24 -right-24 w-60 h-60 bg-primary/15 rounded-full blur-3xl pointer-events-none" />

        {/* Close Button */}
        <Dialog.Close
          type="button"
          aria-label="Close About dialog"
          className="absolute right-4 top-4 rounded-lg p-1.5 text-muted-foreground hover:bg-accent hover:text-foreground focus-visible:outline focus-visible:outline-2 focus-visible:outline-ring transition-colors"
        >
          <X className="h-4 w-4" />
        </Dialog.Close>

        {/* Header Branding */}
        <div className="flex items-center gap-4 mb-6">
          <div className="relative flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl border border-primary/30 bg-primary/10 text-primary">
            <Sparkles className="h-7 w-7" />
          </div>

          <div className="flex flex-col">
            <div className="flex items-center gap-2">
              <Dialog.Title className="text-2xl font-bold tracking-tight text-foreground font-mono">
                DocHarvest
              </Dialog.Title>
              <Badge variant="outline" className="px-2 py-0.5 text-xs font-mono font-semibold bg-primary/10 text-primary border-primary/30">
                v{appVersion}
              </Badge>
            </div>
            <Dialog.Description className="text-xs text-muted-foreground mt-0.5">
              Turn Any Documentation Site into LLM-Ready Markdown, Vector Context &amp; Offline Books
            </Dialog.Description>
          </div>
        </div>

        {/* Specs Matrix */}
        <div className="grid grid-cols-2 gap-2.5 mb-5 text-xs">
          <div className="p-3 rounded-xl border border-border/60 bg-muted/40 flex flex-col gap-1">
            <div className="flex items-center gap-1.5 text-muted-foreground font-medium">
              <Cpu className="h-3.5 w-3.5 text-muted-foreground" />
              <span>Engine Core</span>
            </div>
            <span className="font-mono text-xs font-semibold text-foreground truncate">
              {engineVersion}
            </span>
          </div>

          <div className="p-3 rounded-xl border border-border/60 bg-muted/40 flex flex-col gap-1">
            <div className="flex items-center gap-1.5 text-muted-foreground font-medium">
              <Terminal className="h-3.5 w-3.5 text-muted-foreground" />
              <span>Runtime &amp; GUI</span>
            </div>
            <span className="font-mono text-xs font-semibold text-foreground truncate">
              React 18 + WebView2 · Python {systemInfo?.python || "3.12"}
            </span>
          </div>

          <div className="p-3 rounded-xl border border-border/60 bg-muted/40 flex flex-col gap-1">
            <div className="flex items-center gap-1.5 text-muted-foreground font-medium">
              <FileCode className="h-3.5 w-3.5 text-muted-foreground" />
              <span>AI Integration</span>
            </div>
            <span className="font-mono text-xs font-semibold text-foreground truncate">
              FastMCP Server · RAG JSONL · llms.txt
            </span>
          </div>

          <div className="p-3 rounded-xl border border-border/60 bg-muted/40 flex flex-col gap-1">
            <div className="flex items-center gap-1.5 text-muted-foreground font-medium">
              <ShieldCheck className="h-3.5 w-3.5 text-primary" />
              <span>License &amp; Privacy</span>
            </div>
            <span className="font-mono text-xs font-semibold text-foreground truncate">
              MIT License · Local Storage
            </span>
          </div>
        </div>

        {/* Feature Highlights */}
        <div className="p-3.5 rounded-xl border border-border/60 bg-muted/20 mb-5 space-y-1.5 text-xs text-muted-foreground">
          <div className="flex items-center gap-2 text-foreground font-medium">
            <CheckCircle2 className="h-3.5 w-3.5 text-muted-foreground" />
            <span>Universal Scoper &amp; AST Cleaner for GitBook, Mintlify, Docusaurus &amp; SPAs</span>
          </div>
          <div className="flex items-center gap-2 text-foreground font-medium">
            <CheckCircle2 className="h-3.5 w-3.5 text-muted-foreground" />
            <span>Deterministic Four-Part Output Contract (Pages, book.md, llms.txt, PDF)</span>
          </div>
          <div className="flex items-center gap-2 text-foreground font-medium">
            <CheckCircle2 className="h-3.5 w-3.5 text-muted-foreground" />
            <span>Domain Locks with Automatic Dead-Process PID Reclamation</span>
          </div>
        </div>

        {/* Made with Love Banner */}
        <div className="flex items-center justify-between p-3.5 rounded-xl border border-border bg-muted/40 mb-5">
          <div className="flex items-center gap-2">
            <Heart className="h-4 w-4 text-primary fill-primary" />
            <span className="text-xs font-semibold text-foreground">
              Made with Love by <span className="text-muted-foreground font-bold">{authorName}</span>
            </span>
          </div>
          <span className="text-xs font-mono text-muted-foreground">
            shettyrohan2@gmail.com
          </span>
        </div>

        {/* Action Links */}
        <div className="flex items-center justify-between pt-2 border-t border-border/60">
          <div className="flex items-center gap-3">
            <a
              href="https://github.com/RohannShetty/DocHarvest"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground transition-colors font-medium"
            >
              <Github className="h-3.5 w-3.5" />
              <span>GitHub Repo</span>
              <ExternalLink className="h-3 w-3 opacity-60" />
            </a>

            <a
              href="https://rohannshetty.github.io/DocHarvest/"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground transition-colors font-medium"
            >
              <Globe className="h-3.5 w-3.5" />
              <span>Showcase Site</span>
              <ExternalLink className="h-3 w-3 opacity-60" />
            </a>
          </div>

          <Dialog.Close asChild>
          <Button
            size="sm" 
            className="h-8 px-4 text-xs font-semibold bg-primary text-primary-foreground hover:bg-primary/90 shadow-sm interactive-scale"
          >
            Got it
          </Button>
          </Dialog.Close>
        </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}

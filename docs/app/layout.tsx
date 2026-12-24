import type { Metadata, Viewport } from "next";
import { Archivo, Geist_Mono } from "next/font/google";
import { ThemeProvider } from "@/components/ThemeProvider";
import { VERSION } from "../lib/version";
import { CANONICAL_URL, LLMS_URL, OG_IMAGE, OG_IMAGE_URL, SITE_ORIGIN, PRIVATE_PREVIEW } from "../lib/site";
import { PRODUCT_FACTS, STATS } from "../lib/stats";
import "./globals.css";

// Archivo carries the prose at its normal width and is narrowed (font-stretch)
// for the matched term; Geist Mono carries every number, path and command.
const archivo = Archivo({
  variable: "--font-archivo",
  subsets: ["latin"],
  axes: ["wdth"],
  display: "swap",
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
  display: "swap",
});

// Site-wide product and website structured data
const jsonLd = {
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "SoftwareApplication",
      name: "DocHarvest",
      alternateName: ["docharvest", "DocHarvest CLI", "DocHarvest FastMCP"],
      applicationCategory: "DeveloperApplication",
      operatingSystem: "Windows, macOS, Linux",
      softwareVersion: VERSION,
      url: SITE_ORIGIN,
      codeRepository: "https://github.com/RohannShetty/DocHarvest",
      programmingLanguage: ["Python", "TypeScript"],
      image: OG_IMAGE_URL,
      sameAs: [
        "https://github.com/RohannShetty/DocHarvest",
        "https://pypi.org/project/docharvest/",
      ],
      releaseNotes: `https://github.com/RohannShetty/DocHarvest/releases/tag/v${VERSION}`,
      downloadUrl: "https://github.com/RohannShetty/DocHarvest/releases",
      description:
        "Capture supported public documentation and web content into local Markdown and searchable files with optional JSONL and PDF exports. MIT-licensed; connect an agent over local MCP.",
      license: "https://opensource.org/licenses/MIT",
      author: {
        "@type": "Person",
        name: "Rohan Shetty",
        url: "https://github.com/RohannShetty",
      },
      offers: {
        "@type": "Offer",
        price: "0",
        priceCurrency: "USD",
        availability: "https://schema.org/InStock",
      },
      featureList: [
        `${PRODUCT_FACTS.dedicatedProviders} dedicated documentation platform detectors plus a generic fallback`,
        "Four-Part Output Contract: pages/, book.md, llms.txt, and a search index",
        "Optional RAG JSONL export with SHA-256 frontmatter provenance",
        "Optional PDF handbook export (fpdf2)",
        "Embedded SQLite FTS5 BM25 search index",
        `FastMCP v2 server with ${STATS.mcpTools} stdio tools for AI coding agents`,
        "Bundled documentation skill and client-specific configuration routes",
      ],
    },
    {
      "@type": "WebSite",
      name: "DocHarvest Documentation Compiler",
      url: SITE_ORIGIN,
      description: "Compile public documentation and supported web content into local Markdown, RAG datasets, and FastMCP tools.",
    },
  ],
};

/** DOCHARVEST FIELDNOTES — align browser chrome to the light and dark sheet surfaces. */
export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  colorScheme: "light",
  themeColor: "#F6F5EF",
};

export const metadata: Metadata = {
  // Only used to resolve what little stays relative (the favicon route). Every
  // URL that matters below is absolute — see the note in lib/site.ts.
  metadataBase: new URL(SITE_ORIGIN),
  title: "DocHarvest — Documentation Compiler for LLMs, RAG & MCP",
  description:
    "Capture supported public documentation and web content into local Markdown and searchable files. Optional JSONL and PDF exports; connect an agent over local MCP.",
  alternates: {
    canonical: CANONICAL_URL,
    // The product's own manifest, advertised to agents and crawlers through
    // <link rel="alternate" type="text/plain">. Declared here instead of a
    // hand-written <link> so it cannot drift from the canonical URL.
    types: { "text/plain": LLMS_URL },
  },
  authors: [{ name: "Rohan Shetty", url: "https://github.com/RohannShetty" }],
  openGraph: {
    locale: "en_US",
    title: "DocHarvest — Documentation Compiler for LLMs, RAG & MCP",
    description:
      "Capture supported public documentation and web content into local Markdown and searchable files. Optional JSONL and PDF exports; free and open source.",
    url: CANONICAL_URL,
    siteName: "DocHarvest",
    type: "website",
    images: [
      {
        url: OG_IMAGE.url,
        width: OG_IMAGE.width,
        height: OG_IMAGE.height,
        alt: OG_IMAGE.alt,
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "DocHarvest — Documentation Compiler for LLMs, RAG & MCP",
    description:
      "Local Markdown and searchable public web content, with optional JSONL and PDF exports and a local MCP server.",
    creator: "@rohan__shetty",
    // Same card as Open Graph. These used to point at different files with
    // different aspect ratios, so a link previewed differently on X than on
    // Slack or LinkedIn.
    images: [OG_IMAGE.url],
  },
  robots: {
    index: !PRIVATE_PREVIEW,
    follow: !PRIVATE_PREVIEW,
    googleBot: {
      index: !PRIVATE_PREVIEW,
      follow: !PRIVATE_PREVIEW,
      "max-video-preview": -1,
      "max-image-preview": "large",
      "max-snippet": -1,
    },
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html
      lang="en"
      className={`${archivo.variable} ${geistMono.variable} h-full antialiased light`}
      suppressHydrationWarning
    >
      <head>
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
        />
        <script
          dangerouslySetInnerHTML={{
            __html: `
              try {
                var saved = localStorage.getItem('theme');
                if (saved === 'dark') {
                  document.documentElement.classList.replace('light', 'dark');
                  var scheme = document.querySelector('meta[name="color-scheme"]');
                  if (scheme) scheme.setAttribute('content', 'dark');
                  var color = document.querySelector('meta[name="theme-color"]');
                  if (color) color.setAttribute('content', '#0D1C19');
                }
              } catch (e) {}
            `,
          }}
        />
      </head>
      <body className="min-h-full flex flex-col bg-bond text-ink transition-colors duration-300">
        <ThemeProvider>
          {children}
        </ThemeProvider>
      </body>
    </html>
  );
}

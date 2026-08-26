"use client";

import "./markdown-styles.css";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeKatex from "rehype-katex";
import remarkMath from "remark-math";
import { FC, memo, useState } from "react";
import { CheckIcon, CopyIcon, ExternalLink, Briefcase, MapPin, Building2, ShieldCheck, Sparkles, AlertCircle } from "lucide-react";
import { SyntaxHighlighter } from "@/components/thread/syntax-highlighter";
import { TooltipIconButton } from "@/components/thread/tooltip-icon-button";
import { cn } from "@/lib/utils";

import "katex/dist/katex.min.css";

interface CodeHeaderProps {
  language?: string;
  code: string;
}

const useCopyToClipboard = ({
  copiedDuration = 3000,
}: {
  copiedDuration?: number;
} = {}) => {
  const [isCopied, setIsCopied] = useState<boolean>(false);

  const copyToClipboard = (value: string) => {
    if (!value) return;

    navigator.clipboard.writeText(value).then(() => {
      setIsCopied(true);
      setTimeout(() => setIsCopied(false), copiedDuration);
    });
  };

  return { isCopied, copyToClipboard };
};

const CodeHeader: FC<CodeHeaderProps> = ({ language, code }) => {
  const { isCopied, copyToClipboard } = useCopyToClipboard();
  const onCopy = () => {
    if (!code || isCopied) return;
    copyToClipboard(code);
  };

  return (
    <div className="flex items-center justify-between gap-4 rounded-t-lg bg-slate-900/90 border-b border-slate-800 px-4 py-2 text-xs font-mono text-cyan-400">
      <span className="uppercase font-semibold tracking-wider">{language || "code"}</span>
      <TooltipIconButton tooltip="Copy code" onClick={onCopy}>
        {!isCopied && <CopyIcon className="size-3.5" />}
        {isCopied && <CheckIcon className="size-3.5 text-emerald-400" />}
      </TooltipIconButton>
    </div>
  );
};

const defaultComponents: any = {
  h1: ({ className, ...props }: { className?: string }) => (
    <h1
      className={cn(
        "mb-6 mt-2 font-display text-2xl font-bold tracking-tight text-white/95 border-b border-slate-800/80 pb-3 flex items-center gap-2.5",
        className,
      )}
      {...props}
    />
  ),
  h2: ({ className, ...props }: { className?: string }) => (
    <h2
      className={cn(
        "mt-6 mb-3 font-display text-xl font-semibold tracking-tight text-white/90 flex items-center gap-2",
        className,
      )}
      {...props}
    />
  ),
  h3: ({ className, ...props }: { className?: string }) => (
    <h3
      className={cn(
        "mt-5 mb-2.5 font-display text-lg font-medium tracking-tight text-cyan-300 flex items-center gap-2",
        className,
      )}
      {...props}
    />
  ),
  p: ({ className, ...props }: { className?: string }) => (
    <p
      className={cn("mt-3 mb-3 leading-relaxed text-slate-300 font-normal", className)}
      {...props}
    />
  ),
  a: ({ className, href, children, ...props }: { className?: string; href?: string; children?: React.ReactNode }) => {
    const isJobLink = href?.includes("http") || href?.includes("linkedin") || href?.includes("greenhouse") || href?.includes("lever") || href?.includes("ashby");
    
    return (
      <a
        href={href}
        target="_blank"
        rel="noopener noreferrer"
        className={cn(
          "inline-flex items-center gap-1 font-medium text-cyan-400 hover:text-cyan-300 transition-colors hover:underline underline-offset-4 decoration-cyan-500/40",
          isJobLink && "bg-cyan-950/40 px-2 py-0.5 rounded-md border border-cyan-800/50 hover:border-cyan-500/80 text-cyan-200 no-underline font-semibold shadow-xs",
          className,
        )}
        {...props}
      >
        {children}
        <ExternalLink className="size-3 opacity-70 ml-0.5 shrink-0" />
      </a>
    );
  },
  blockquote: ({ className, ...props }: { className?: string }) => (
    <blockquote
      className={cn(
        "border-l-2 border-cyan-500/60 bg-slate-900/40 px-4 py-2.5 rounded-r-lg my-4 italic text-slate-300 font-normal",
        className
      )}
      {...props}
    />
  ),
  ul: ({ className, ...props }: { className?: string }) => (
    <ul
      className={cn("my-3 space-y-2 text-slate-300", className)}
      {...props}
    />
  ),
  ol: ({ className, ...props }: { className?: string }) => (
    <ol
      className={cn("my-3 space-y-2 list-decimal ml-5 text-slate-300", className)}
      {...props}
    />
  ),
  li: ({ className, children, ...props }: { className?: string; children?: React.ReactNode }) => {
    return (
      <li className={cn("leading-relaxed flex items-start gap-2", className)} {...props}>
        <span className="text-cyan-400/80 mt-1 shrink-0 text-xs">?</span>
        <div className="flex-1">{children}</div>
      </li>
    );
  },
  hr: ({ className, ...props }: { className?: string }) => (
    <hr
      className={cn("my-6 border-slate-800/80", className)}
      {...props}
    />
  ),
  table: ({ className, ...props }: { className?: string }) => (
    <div className="my-4 overflow-hidden rounded-xl border border-slate-800 bg-slate-950/60">
      <table
        className={cn(
          "w-full border-collapse text-sm text-slate-300",
          className,
        )}
        {...props}
      />
    </div>
  ),
  th: ({ className, ...props }: { className?: string }) => (
    <th
      className={cn(
        "border-b border-slate-800 bg-slate-900/80 px-4 py-2.5 text-left font-semibold text-slate-200 font-mono text-xs uppercase tracking-wider",
        className,
      )}
      {...props}
    />
  ),
  td: ({ className, ...props }: { className?: string }) => (
    <td
      className={cn(
        "border-b border-slate-900 px-4 py-2.5 text-left text-slate-300 text-sm",
        className,
      )}
      {...props}
    />
  ),
  pre: ({ className, ...props }: { className?: string }) => (
    <pre
      className={cn(
        "max-w-4xl overflow-x-auto rounded-lg bg-slate-950 border border-slate-800/90 text-slate-200 shadow-lg my-3 font-mono text-xs",
        className,
      )}
      {...props}
    />
  ),
  code: ({
    className,
    children,
    ...props
  }: {
    className?: string;
    children: React.ReactNode;
  }) => {
    const match = /language-(\w+)/.exec(className || "");

    if (match) {
      const language = match[1];
      const code = String(children).replace(/\n$/, "");

      return (
        <>
          <CodeHeader
            language={language}
            code={code}
          />
          <SyntaxHighlighter
            language={language}
            className={className}
          >
            {code}
          </SyntaxHighlighter>
        </>
      );
    }

    return (
      <code
        className={cn(
          "rounded bg-slate-800/80 border border-slate-700/50 px-1.5 py-0.5 font-mono text-xs text-cyan-300 font-medium",
          className
        )}
        {...props}
      >
        {children}
      </code>
    );
  },
};

const MarkdownTextImpl: FC<{ children: string }> = ({ children }) => {
  return (
    <div className="markdown-content text-[15px]">
      <ReactMarkdown
        remarkPlugins={[remarkGfm, remarkMath]}
        rehypePlugins={[rehypeKatex]}
        components={defaultComponents}
      >
        {children}
      </ReactMarkdown>
    </div>
  );
};

export const MarkdownText = memo(MarkdownTextImpl);


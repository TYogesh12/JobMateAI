import { AIMessage, ToolMessage } from "@langchain/langgraph-sdk";
import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { ChevronDown, ChevronUp, Terminal, Wrench, CheckCircle2 } from "lucide-react";

function isComplexValue(value: any): boolean {
  return Array.isArray(value) || (typeof value === "object" && value !== null);
}

export function ToolCalls({
  toolCalls,
}: {
  toolCalls: AIMessage["tool_calls"];
}) {
  if (!toolCalls || toolCalls.length === 0) return null;

  return (
    <div className="mx-auto grid max-w-4xl grid-rows-[1fr_auto] gap-2 w-full my-1">
      {toolCalls.map((tc, idx) => {
        const args = tc.args as Record<string, any>;
        const hasArgs = Object.keys(args).length > 0;
        return (
          <div
            key={idx}
            className="overflow-hidden rounded-xl border border-slate-800/90 bg-slate-950/70 text-xs font-mono shadow-xs"
          >
            <div className="flex items-center gap-2 border-b border-slate-800/80 bg-slate-900/80 px-3.5 py-2 text-cyan-300">
              <Wrench className="size-3.5 text-cyan-400 shrink-0" />
              <span className="font-semibold">{tc.name}</span>
              {tc.id && (
                <span className="ml-auto rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-400">
                  {tc.id.slice(0, 8)}
                </span>
              )}
            </div>
            {hasArgs ? (
              <div className="p-2.5 overflow-x-auto max-h-48">
                <table className="min-w-full divide-y divide-slate-800/60">
                  <tbody className="divide-y divide-slate-800/40">
                    {Object.entries(args).map(([key, value], argIdx) => (
                      <tr key={argIdx}>
                        <td className="px-2.5 py-1 text-slate-400 font-medium whitespace-nowrap align-top">
                          {key}
                        </td>
                        <td className="px-2.5 py-1 text-slate-200 break-all">
                          {isComplexValue(value) ? (
                            <pre className="text-[11px] bg-slate-900 p-1.5 rounded border border-slate-800 text-cyan-200">
                              {JSON.stringify(value, null, 2)}
                            </pre>
                          ) : (
                            String(value)
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="p-2 text-slate-500 text-[11px]">No parameters</div>
            )}
          </div>
        );
      })}
    </div>
  );
}

export function ToolResult({ message }: { message: ToolMessage }) {
  const [isExpanded, setIsExpanded] = useState(false);

  let parsedContent: any;
  let isJsonContent = false;

  try {
    if (typeof message.content === "string") {
      parsedContent = JSON.parse(message.content);
      isJsonContent = isComplexValue(parsedContent);
    }
  } catch {
    parsedContent = message.content;
  }

  const contentStr = isJsonContent
    ? JSON.stringify(parsedContent, null, 2)
    : String(message.content);
  const contentLines = contentStr.split("\n");
  const shouldTruncate = contentLines.length > 4 || contentStr.length > 400;
  const displayedContent =
    shouldTruncate && !isExpanded
      ? contentStr.length > 400
        ? contentStr.slice(0, 400) + "..."
        : contentLines.slice(0, 4).join("\n") + "\n..."
      : contentStr;

  return (
    <div className="mx-auto grid max-w-4xl grid-rows-[1fr_auto] gap-2 w-full my-1 font-mono text-xs">
      <div className="overflow-hidden rounded-xl border border-slate-800 bg-slate-950/80 shadow-xs">
        <div className="flex items-center justify-between border-b border-slate-800 bg-slate-900/90 px-3.5 py-2 text-emerald-400">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="size-3.5 text-emerald-400" />
            <span className="font-semibold text-slate-200">
              Output: {message.name || "Tool Result"}
            </span>
          </div>
          {message.tool_call_id && (
            <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-400">
              {message.tool_call_id.slice(0, 8)}
            </span>
          )}
        </div>
        <div className="p-3 bg-slate-950/90">
          <pre className="text-[11px] text-slate-300 overflow-x-auto whitespace-pre-wrap">
            {displayedContent}
          </pre>
          {shouldTruncate && (
            <button
              onClick={() => setIsExpanded(!isExpanded)}
              className="mt-2 flex items-center gap-1 text-[11px] text-cyan-400 hover:text-cyan-300 transition-colors cursor-pointer"
            >
              {isExpanded ? (
                <>
                  <ChevronUp className="size-3" /> Show less
                </>
              ) : (
                <>
                  <ChevronDown className="size-3" /> Show full trace
                </>
              )}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}


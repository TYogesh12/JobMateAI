"use client";

import { useStreamContext } from "@/providers/Stream";
import { FormEvent, useId, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { ContentBlocksPreview } from "@/components/thread/ContentBlocksPreview";
import { useFileUpload } from "@/hooks/use-file-upload";
import {
  DO_NOT_RENDER_ID_PREFIX,
  getContentString,
  hasNoAIOrToolMessagesInList,
} from "@/components/thread/utils";
import {
  StickToBottom,
  useStickToBottomContext,
} from "use-stick-to-bottom";
import { ArrowDown, LoaderCircle, Plus, Sparkles, Compass, Shield, Radar, Database, RefreshCw, SendHorizontal } from "lucide-react";
import { HumanMessage } from "@/components/thread/messages/human";
import {
  AssistantMessage,
  AssistantMessageLoading,
} from "@/components/thread/messages/ai";
import { cn } from "@/lib/utils";
import { TooltipIconButton } from "@/components/thread/tooltip-icon-button";
import { useQueryState, parseAsBoolean } from "nuqs";
import { Switch } from "@/components/ui/switch";
import { Label } from "@/components/ui/label";
import {
  ArtifactContent,
  ArtifactTitle,
  useArtifact,
} from "@/components/thread/artifact";
import { XIcon } from "lucide-react";
import { motion } from "framer-motion";
import { Checkpoint, Message } from "@langchain/langgraph-sdk";

function ScrollToBottom({ className }: { className?: string }) {
  const { isAtBottom, scrollToBottom } = useStickToBottomContext();

  if (isAtBottom) return null;
  return (
    <Button
      variant="outline"
      size="icon"
      className={cn("bg-slate-900/90 border-slate-700 text-cyan-400 hover:bg-slate-800 rounded-full shadow-lg", className)}
      onClick={() => scrollToBottom()}
    >
      <ArrowDown className="size-4" />
    </Button>
  );
}

function StickyToBottomContent(props: {
  content: React.ReactNode;
  footer?: React.ReactNode;
  className?: string;
  contentClassName?: string;
}) {
  const context = useStickToBottomContext();

  return (
    <div
      ref={context.scrollRef}
      style={{ width: "100%", height: "100%" }}
      className={props.className}
    >
      <div
        ref={context.contentRef}
        className={props.contentClassName}
      >
        {props.content}
      </div>
      {props.footer}
    </div>
  );
}

export function Thread() {
  const [input, setInput] = useState("");
  const [hideToolCalls, setHideToolCalls] = useQueryState(
    "hideToolCalls",
    parseAsBoolean.withDefault(false),
  );

  const stream = useStreamContext();
  const { artifact, closeArtifact } = useArtifact();

  const {
    contentBlocks,
    removeBlock,
    dropRef,
    dragOver,
    handlePaste,
    handleFileUpload,
  } = useFileUpload();

  const messages = stream.messages;
  const isLoading = stream.isLoading;

  const lastMessage = messages[messages.length - 1];
  const hasNoAIOrToolMessages = hasNoAIOrToolMessagesInList(messages);
  const chatStarted = messages.length > 0;
  const firstTokenReceived =
    lastMessage?.type === "ai" &&
    (lastMessage.content.length > 0 ||
      (lastMessage.tool_calls && lastMessage.tool_calls.length > 0));

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (isLoading) return;
    if (!input.trim() && contentBlocks.length === 0) return;

    stream.submit(
      {
        messages: [
          {
            type: "human",
            content: input,
          },
        ],
      },
      {
        streamMode: ["values"],
        streamSubgraphs: true,
      },
    );

    setInput("");
  };

  const handleQuickAction = (text: string) => {
    setInput(text);
  };

  const handleRegenerate = (parentCheckpoint: Checkpoint | null | undefined) => {
    stream.submit(
      {},
      {
        checkpoint: parentCheckpoint,
        streamMode: ["values"],
        streamSubgraphs: true,
      },
    );
  };

  return (
    <div className="flex h-screen w-full bg-[#090D16] text-slate-100 antialiased overflow-hidden">
      <div className="grid h-full w-full grid-cols-[1fr_auto]">
        <motion.div
          layout
          className="relative flex h-full w-full flex-col overflow-hidden"
        >
          {/* Top Bar Header */}
          <div className="flex items-center justify-between border-b border-slate-800/80 bg-slate-950/60 px-6 py-3.5 backdrop-blur-md z-20">
            <div className="flex items-center gap-3">
              <div className="flex size-9 items-center justify-center rounded-xl bg-gradient-to-tr from-cyan-600 to-blue-600 shadow-md shadow-cyan-500/20">
                <Radar className="size-5 text-white animate-[pulse_4s_ease-in-out_infinite]" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="font-display font-bold tracking-tight text-white text-base">JobMateAI</h2>
                  <span className="rounded-full border border-cyan-500/30 bg-cyan-950/40 px-2 py-0.5 text-[10px] font-mono font-medium text-cyan-300">
                    v2.0 AUTONOMOUS
                  </span>
                </div>
                <p className="text-xs text-slate-400 font-mono">
                  ATS  LinkedIn  Naukri  Notion Sync
                </p>
              </div>
            </div>

            {/* Ingestion & Pipeline Radar Indicators */}
            <div className="hidden md:flex items-center gap-4 text-xs font-mono">
              <div className="flex items-center gap-1.5 rounded-full border border-slate-800 bg-slate-900/60 px-3 py-1 text-slate-300">
                <span className="size-2 rounded-full bg-emerald-400 animate-pulse" />
                <span>Greenhouse/Lever</span>
              </div>
              <div className="flex items-center gap-1.5 rounded-full border border-slate-800 bg-slate-900/60 px-3 py-1 text-slate-300">
                <span className="size-2 rounded-full bg-cyan-400" />
                <span>JobSpy</span>
              </div>
              <div className="flex items-center gap-1.5 rounded-full border border-slate-800 bg-slate-900/60 px-3 py-1 text-slate-300">
                <span className="size-2 rounded-full bg-purple-400" />
                <span>Notion Leaky Bucket</span>
              </div>
            </div>
          </div>

          <StickToBottom className="relative flex-1 overflow-hidden">
            <StickyToBottomContent
              className={cn(
                "absolute inset-0 overflow-y-scroll px-4 [&::-webkit-scrollbar]:w-1.5 [&::-webkit-scrollbar-thumb]:rounded-full [&::-webkit-scrollbar-thumb]:bg-slate-700 [&::-webkit-scrollbar-track]:bg-transparent",
                !chatStarted && "pt-[15vh] flex flex-col items-stretch h-full grid grid-rows-[1fr_auto]",
                chatStarted && "grid grid-rows-[1fr_auto]",
              )}
              contentClassName="pt-6 pb-24 max-w-4xl mx-auto flex flex-col gap-5 w-full"
              content={
                <>
                  {!chatStarted && (
                    <div className="flex flex-col items-center text-center max-w-2xl mx-auto px-4 mb-8">
                      <div className="size-16 rounded-2xl bg-gradient-to-tr from-cyan-500/20 to-blue-500/10 border border-cyan-500/30 flex items-center justify-center mb-5 cyan-glow">
                        <Radar className="size-8 text-cyan-400" />
                      </div>
                      <h1 className="text-3xl font-display font-bold tracking-tight text-white mb-2">
                        Autonomous Job Intelligence Deck
                      </h1>
                      <p className="text-slate-400 text-sm max-w-md leading-relaxed mb-6">
                        Discover 0-2 yrs AI & Python jobs across India and global remote. Evaluated against your profile with zero senior noise.
                      </p>

                      {/* Quick Action Command Chips */}
                      <div className="flex flex-wrap justify-center gap-2.5 max-w-lg">
                        <button
                          onClick={() => handleQuickAction("Scan and evaluate fresh AI Engineer roles in India")}
                          className="flex items-center gap-1.5 text-xs font-medium bg-slate-900/80 hover:bg-slate-850 border border-slate-800 hover:border-cyan-500/40 text-slate-200 px-3.5 py-2 rounded-xl transition-all shadow-xs cursor-pointer"
                        >
                          <Sparkles className="size-3.5 text-cyan-400" />
                          <span>Scan Fresh AI Roles (India)</span>
                        </button>
                        <button
                          onClick={() => handleQuickAction("Find remote Generative AI and LLM roles")}
                          className="flex items-center gap-1.5 text-xs font-medium bg-slate-900/80 hover:bg-slate-850 border border-slate-800 hover:border-cyan-500/40 text-slate-200 px-3.5 py-2 rounded-xl transition-all shadow-xs cursor-pointer"
                        >
                          <Compass className="size-3.5 text-emerald-400" />
                          <span>Remote GenAI & Agents</span>
                        </button>
                        <button
                          onClick={() => handleQuickAction("Sync evaluated strong matches to Notion")}
                          className="flex items-center gap-1.5 text-xs font-medium bg-slate-900/80 hover:bg-slate-850 border border-slate-800 hover:border-cyan-500/40 text-slate-200 px-3.5 py-2 rounded-xl transition-all shadow-xs cursor-pointer"
                        >
                          <Database className="size-3.5 text-purple-400" />
                          <span>Trigger Notion Sync</span>
                        </button>
                      </div>
                    </div>
                  )}

                  {messages
                    .filter((m) => !m.id?.startsWith(DO_NOT_RENDER_ID_PREFIX))
                    .map((message, index) =>
                      message.type === "human" ? (
                        <HumanMessage
                          key={message.id || `${message.type}-${index}`}
                          message={message}
                          isLoading={isLoading}
                        />
                      ) : (
                        <AssistantMessage
                          key={message.id || `${message.type}-${index}`}
                          message={message}
                          isLoading={isLoading}
                          handleRegenerate={handleRegenerate}
                        />
                      ),
                    )}

                  {hasNoAIOrToolMessages && !!stream.interrupt && (
                    <AssistantMessage
                      key="interrupt-msg"
                      message={undefined}
                      isLoading={isLoading}
                      handleRegenerate={handleRegenerate}
                    />
                  )}
                  {isLoading && !firstTokenReceived && (
                    <AssistantMessageLoading />
                  )}
                </>
              }
              footer={
                <div className="sticky bottom-0 flex flex-col items-center bg-gradient-to-t from-[#090D16] via-[#090D16]/95 to-transparent pt-6 pb-6 px-4">
                  <ScrollToBottom className="animate-in fade-in-0 zoom-in-95 absolute bottom-full left-1/2 mb-3 -translate-x-1/2" />

                  <div
                    ref={dropRef}
                    className={cn(
                      "bg-slate-950/80 backdrop-blur-xl border border-slate-800/90 relative z-10 mx-auto w-full max-w-4xl rounded-2xl shadow-2xl transition-all focus-within:border-cyan-500/60 focus-within:ring-1 focus-within:ring-cyan-500/20",
                      dragOver && "border-cyan-500 border-2",
                    )}
                  >
                    <form
                      onSubmit={handleSubmit}
                      className="mx-auto grid max-w-4xl grid-rows-[1fr_auto] gap-2 p-2"
                    >
                      <ContentBlocksPreview
                        blocks={contentBlocks}
                        onRemove={removeBlock}
                      />
                      <textarea
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        onPaste={handlePaste}
                        onKeyDown={(e) => {
                          if (
                            e.key === "Enter" &&
                            !e.shiftKey &&
                            !e.metaKey &&
                            !e.nativeEvent.isComposing
                          ) {
                            e.preventDefault();
                            const el = e.target as HTMLElement | undefined;
                            const form = el?.closest("form");
                            form?.requestSubmit();
                          }
                        }}
                        placeholder="Search AI roles, check matches, or sync to Notion..."
                        className="field-sizing-content resize-none border-none bg-transparent px-3.5 pt-2 pb-0 text-slate-100 placeholder:text-slate-500 shadow-none ring-0 outline-none focus:ring-0 focus:outline-none text-sm min-h-[48px]"
                      />

                      <div className="flex items-center justify-between gap-4 px-2 pt-2 border-t border-slate-900/60">
                        <div className="flex items-center gap-4">
                          <div className="flex items-center space-x-2">
                            <Switch
                              id="render-tool-calls"
                              checked={hideToolCalls ?? false}
                              onCheckedChange={setHideToolCalls}
                            />
                            <Label
                              htmlFor="render-tool-calls"
                              className="text-xs text-slate-400 font-mono cursor-pointer"
                            >
                              Hide Tool Traces
                            </Label>
                          </div>
                          <Label
                            htmlFor="file-input"
                            className="flex cursor-pointer items-center gap-1.5 text-xs text-slate-400 hover:text-cyan-400 transition-colors font-mono"
                          >
                            <Plus className="size-4" />
                            <span>Upload Resume</span>
                          </Label>
                          <input
                            id="file-input"
                            type="file"
                            onChange={handleFileUpload}
                            multiple
                            accept="image/jpeg,image/png,image/gif,image/webp,application/pdf"
                            className="hidden"
                          />
                        </div>

                        {stream.isLoading ? (
                          <Button
                            key="stop"
                            onClick={() => stream.stop()}
                            variant="destructive"
                            size="sm"
                            className="rounded-xl px-4 text-xs font-medium"
                          >
                            <LoaderCircle className="size-3.5 animate-spin mr-1" />
                            Stop
                          </Button>
                        ) : (
                          <Button
                            type="submit"
                            size="sm"
                            className="bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold rounded-xl px-4 text-xs shadow-md shadow-cyan-500/20 transition-all cursor-pointer"
                            disabled={
                              isLoading ||
                              (!input.trim() && contentBlocks.length === 0)
                            }
                          >
                            <SendHorizontal className="size-3.5 mr-1" />
                            Run
                          </Button>
                        )}
                      </div>
                    </form>
                  </div>
                </div>
              }
            />
          </StickToBottom>
        </motion.div>

        {/* Side Artifact Panel */}
        <div className="relative flex flex-col border-l border-slate-800/80 bg-slate-950/90 backdrop-blur-md">
          <div className="absolute inset-0 flex min-w-[32vw] flex-col">
            <div className="grid grid-cols-[1fr_auto] border-b border-slate-800 p-4">
              <ArtifactTitle className="truncate overflow-hidden text-sm font-mono text-cyan-300" />
              <button
                onClick={closeArtifact}
                className="cursor-pointer text-slate-400 hover:text-white transition-colors"
              >
                <XIcon className="size-5" />
              </button>
            </div>
            <ArtifactContent className="relative flex-grow p-4 overflow-y-auto" />
          </div>
        </div>
      </div>
    </div>
  );
}



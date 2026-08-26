import type { Message } from "@langchain/langgraph-sdk";

export function getContentString(content: Message["content"]): string {
  if (typeof content === "string") return content;
  const texts = content
    .filter((c): c is { type: "text"; text: string } => c.type === "text")
    .map((c) => c.text);
  return texts.join(" ");
}

export const DO_NOT_RENDER_ID_PREFIX = "__do_not_render__";

export function hasNoAIOrToolMessagesInList(messages: Message[]): boolean {
  return !messages.some((m) => m.type === "ai" || m.type === "tool");
}

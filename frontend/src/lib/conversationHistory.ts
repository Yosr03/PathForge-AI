import { getHistory } from "@/services/api";
import type { HistoryItem } from "@/types/chat";

export async function loadConversation(
  sessionId: string,
  signal?: AbortSignal
): Promise<HistoryItem[]> {
  const items: HistoryItem[] = [];
  const limit = 20;
  let offset = 0;

  while (true) {
    const page = await getHistory(
      sessionId,
      limit,
      offset,
      signal
    );

    items.push(...page.items);
    offset += page.items.length;

    if (!page.items.length || offset >= page.total) {
      break;
    }
  }

  return Array.from(
    new Map(items.map(item => [item.id, item])).values()
  ).sort(
    (a, b) =>
      new Date(a.created_at).getTime() -
      new Date(b.created_at).getTime()
  );
}

export function conversationTitle(prompt: string) {
  const question = prompt
    .split("\n\nProfil")[0]
    .replace(/^Question\s*:\s*/i, "")
    .replace(/\s+/g, " ")
    .trim();

  return question.length > 65
    ? question.slice(0, 62) + "..."
    : question || "Conversation";
}

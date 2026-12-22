export type ChatRole = "user" | "bot";

export type ChatMode = "idle" | "ai" | "fallback" | "offline";

export interface Message {
  id: number;
  role: ChatRole;
  content: string;
  createdAt: string;
}

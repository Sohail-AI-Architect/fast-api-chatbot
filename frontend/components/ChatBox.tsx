"use client";

import { useEffect, useRef, useState } from "react";
import type { KeyboardEvent } from "react";
import {
  Code2,
  Compass,
  Lightbulb,
  Loader2,
  PenLine,
  RotateCcw,
  Send,
  Sparkles,
  User,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import type { ChatMode, Message } from "@/types/chat";

const SUGGESTIONS: { icon: LucideIcon; title: string; prompt: string }[] = [
  {
    icon: Lightbulb,
    title: "Explain a concept",
    prompt: "Explain quantum computing in simple terms.",
  },
  {
    icon: PenLine,
    title: "Draft a message",
    prompt: "Draft a professional email to reschedule a meeting.",
  },
  {
    icon: Code2,
    title: "Ask about Python",
    prompt: "What is Python?",
  },
  {
    icon: Compass,
    title: "Meet your assistant",
    prompt: "Who are you and what can you do?",
  },
];

const QUICK_PROMPTS = [
  "What is Python?",
  "Tell me about AI",
  "Who are you?",
  "Help me write an email",
];

const MODE_META: Record<ChatMode, { label: string; dotClass: string; pulse: boolean }> = {
  idle: { label: "Ready", dotClass: "bg-aurora", pulse: false },
  ai: { label: "AI Mode", dotClass: "bg-aurora", pulse: true },
  fallback: { label: "Smart Mode", dotClass: "bg-gold", pulse: true },
  offline: { label: "Offline", dotClass: "bg-rose-500", pulse: false },
};

const OFFLINE_MESSAGE =
  "I can't reach the AetherChat service right now. Please make sure the backend is running, then try again in a moment.";

function formatTime(): string {
  return new Intl.DateTimeFormat(undefined, {
    hour: "numeric",
    minute: "2-digit",
  }).format(new Date());
}

function AssistantMarkdown({ text }: { text: string }) {
  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      components={{
        p: ({ children }) => <p className="mb-3 whitespace-pre-wrap leading-relaxed last:mb-0">{children}</p>,
        strong: ({ children }) => <strong className="font-semibold text-ink">{children}</strong>,
        em: ({ children }) => <em className="italic text-ink/80">{children}</em>,
        ul: ({ children }) => (
          <ul className="mb-3 list-disc space-y-1.5 pl-5 last:mb-0">{children}</ul>
        ),
        ol: ({ children }) => (
          <ol className="mb-3 list-decimal space-y-1.5 pl-5 last:mb-0">{children}</ol>
        ),
        li: ({ children }) => <li className="leading-relaxed">{children}</li>,
        h1: ({ children }) => (
          <h3 className="mb-2 mt-4 font-display text-xl text-ink first:mt-0">{children}</h3>
        ),
        h2: ({ children }) => (
          <h4 className="mb-2 mt-4 text-base font-semibold text-ink first:mt-0">{children}</h4>
        ),
        h3: ({ children }) => (
          <h5 className="mb-1.5 mt-3 text-sm font-semibold text-ink first:mt-0">{children}</h5>
        ),
        blockquote: ({ children }) => (
          <blockquote className="mb-3 border-l-2 border-aether/40 pl-3 italic text-ink/70 last:mb-0">
            {children}
          </blockquote>
        ),
        a: ({ href, children }) => (
          <a
            href={href}
            target="_blank"
            rel="noopener noreferrer"
            className="font-medium text-aether underline decoration-aether/35 underline-offset-2 transition hover:decoration-aether"
          >
            {children}
          </a>
        ),
        hr: () => <hr className="my-3 border-line" />,
        table: ({ children }) => (
          <div className="mb-3 overflow-x-auto last:mb-0">
            <table className="min-w-full border-collapse text-left text-[13px]">{children}</table>
          </div>
        ),
        thead: ({ children }) => <thead className="bg-aether-soft/60 text-ink">{children}</thead>,
        tbody: ({ children }) => <tbody className="divide-y divide-line">{children}</tbody>,
        tr: ({ children }) => <tr className="align-top">{children}</tr>,
        th: ({ children }) => (
          <th className="border border-line px-3 py-2 font-semibold">{children}</th>
        ),
        td: ({ children }) => <td className="border border-line px-3 py-2 text-ink/85">{children}</td>,
        pre: ({ children }) => (
          <pre className="mb-3 overflow-x-auto rounded-xl bg-ink px-4 py-3 text-[13px] leading-relaxed text-cream last:mb-0 [&_code]:bg-transparent [&_code]:p-0 [&_code]:font-mono [&_code]:text-[13px] [&_code]:text-cream">
            {children}
          </pre>
        ),
        code: ({ children }) => (
          <code className="rounded bg-ink/[0.06] px-1.5 py-0.5 font-mono text-[0.85em] text-aether-dark">
            {children}
          </code>
        ),
      }}
    >
      {text}
    </ReactMarkdown>
  );
}

function TypingIndicator() {
  return (
    <div className="flex items-center gap-2 py-0.5 text-ink/55">
      <span className="flex items-center gap-1" aria-hidden="true">
        {[0, 1, 2].map((index) => (
          <span
            key={index}
            className="h-1.5 w-1.5 animate-bounce rounded-full bg-aether/70"
            style={{ animationDelay: `${index * 0.15}s` }}
          />
        ))}
      </span>
      <span className="text-xs font-medium italic">AetherChat is thinking...</span>
    </div>
  );
}

export default function ChatBox() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [streamingId, setStreamingId] = useState<number | null>(null);
  const [mode, setMode] = useState<ChatMode>("idle");

  const nextIdRef = useRef(1);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, streamingId]);

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    const nextHeight = Math.min(el.scrollHeight, 160);
    el.style.height = `${nextHeight}px`;
    el.style.overflowY = el.scrollHeight > 160 ? "auto" : "hidden";
  }, [input]);

  const sendMessage = async (override?: string) => {
    const prompt = (override ?? input).trim();
    if (!prompt || isLoading) return;

    const now = formatTime();
    const userId = nextIdRef.current++;
    const botId = nextIdRef.current++;

    setMessages((prev) => [
      ...prev,
      { id: userId, role: "user", content: prompt, createdAt: now },
      { id: botId, role: "bot", content: "", createdAt: now },
    ]);
    setInput("");
    setIsLoading(true);
    setStreamingId(botId);

    const controller = new AbortController();
    abortRef.current = controller;

    let accumulated = "";

    const updateBot = (content: string) => {
      setMessages((prev) =>
        prev.map((msg) => (msg.id === botId ? { ...msg, content } : msg))
      );
    };

    try {
      const res = await fetch("/api/chat/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: prompt }),
        signal: controller.signal,
      });

      if (!res.ok) {
        const detail = await res.text().catch(() => "");
        updateBot(detail.trim() || OFFLINE_MESSAGE);
        setMode("fallback");
        return;
      }

      const headerMode = res.headers.get("x-aetherchat-mode");
      if (headerMode === "ai") {
        setMode("ai");
      } else if (headerMode === "offline") {
        setMode("offline");
      } else {
        setMode("fallback");
      }

      const reader = res.body?.getReader();
      if (!reader) {
        throw new Error("Streaming is not supported in this browser.");
      }

      const decoder = new TextDecoder();
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        accumulated += decoder.decode(value, { stream: true });
        updateBot(accumulated);
      }
      accumulated += decoder.decode();

      if (!accumulated.trim()) {
        updateBot(OFFLINE_MESSAGE);
        setMode("offline");
        return;
      }
      updateBot(accumulated.trim());
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") {
        return;
      }
      if (accumulated.trim()) {
        updateBot(accumulated.trim());
        setMode("offline");
      } else {
        updateBot(OFFLINE_MESSAGE);
        setMode("offline");
      }
    } finally {
      if (abortRef.current === controller) {
        abortRef.current = null;
        setIsLoading(false);
        setStreamingId(null);
      }
    }
  };

  const clearChat = () => {
    abortRef.current?.abort();
    abortRef.current = null;
    setMessages([]);
    setInput("");
    setIsLoading(false);
    setStreamingId(null);
    setMode("idle");
    textareaRef.current?.focus();
  };

  const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    void sendMessage();
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      void sendMessage();
    }
  };

  const modeMeta = MODE_META[mode];
  const hasConversation = messages.length > 0;

  return (
    <div className="relative z-10 flex h-full min-h-0 flex-1 flex-col">
      <header className="shrink-0 border-b border-line/80 bg-surface/80 backdrop-blur-xl">
        <div className="mx-auto flex w-full max-w-3xl items-center justify-between gap-3 px-4 py-4 sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-aether via-aether-dark to-ink text-white shadow-lifted ring-1 ring-white/20">
              <Sparkles className="h-5 w-5" aria-hidden="true" />
            </div>
            <div className="min-w-0">
              <h1 className="font-display text-[1.9rem] leading-none tracking-tight text-ink sm:text-[2.1rem]">
                AetherChat
              </h1>
              <p className="mt-1 text-[9.5px] font-semibold uppercase tracking-[0.16em] text-aether sm:text-[11px] sm:tracking-[0.18em]">
                <span className="sm:hidden">AI Assistant</span>
                <span className="hidden sm:inline">Intelligent AI Assistant</span>
              </p>
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-2">
            <div
              className="inline-flex items-center gap-2 rounded-full border border-line bg-white/70 px-3 py-1.5 text-xs font-medium text-ink/75"
              title={`Assistant status: ${modeMeta.label}`}
              role="status"
              aria-live="polite"
            >
              <span className="relative flex h-2 w-2" aria-hidden="true">
                {modeMeta.pulse && (
                  <span
                    className={`absolute inline-flex h-full w-full animate-ping rounded-full opacity-60 ${modeMeta.dotClass}`}
                  />
                )}
                <span className={`relative inline-flex h-2 w-2 rounded-full ${modeMeta.dotClass}`} />
              </span>
              <span>{modeMeta.label}</span>
            </div>

            <button
              type="button"
              onClick={clearChat}
              disabled={!hasConversation && !isLoading}
              aria-label="Start a new chat"
              title="New chat"
              className="inline-flex items-center gap-1.5 rounded-full border border-line bg-white/70 px-3 py-1.5 text-xs font-semibold text-ink/70 transition hover:border-aether/40 hover:text-aether focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-aether/35 disabled:cursor-not-allowed disabled:opacity-40 disabled:hover:border-line disabled:hover:text-ink/70"
            >
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden sm:inline">New chat</span>
            </button>
          </div>
        </div>
      </header>

      <section aria-label="Conversation" className="min-h-0 flex-1 overflow-y-auto">
        <div
          className="mx-auto flex w-full max-w-3xl flex-col gap-5 px-4 py-6 sm:gap-6 sm:px-6 sm:py-8"
          role="log"
          aria-live="polite"
          aria-relevant="additions text"
        >
          {!hasConversation ? (
            <div className="animate-rise flex flex-col items-center pt-2 text-center sm:pt-8">
              <div className="mb-5 flex h-16 w-16 items-center justify-center rounded-[1.4rem] bg-gradient-to-br from-aether via-aether-dark to-ink text-white shadow-lifted ring-1 ring-white/20">
                <Sparkles className="h-7 w-7" aria-hidden="true" />
              </div>
              <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-gold">
                AetherChat
              </p>
              <h2 className="mt-2 max-w-lg font-display text-4xl leading-[1.08] tracking-tight text-ink sm:text-5xl">
                How can I help you today?
              </h2>
              <p className="mt-3 max-w-lg text-sm leading-relaxed text-ink/65 sm:text-[15px]">
                Ask anything - from quick explanations to polished drafts. AetherChat adapts to
                your pace and keeps the conversation flowing.
              </p>

              <div className="mt-7 grid w-full max-w-xl grid-cols-1 gap-2.5 sm:grid-cols-2">
                {SUGGESTIONS.map((suggestion) => (
                  <button
                    key={suggestion.prompt}
                    type="button"
                    onClick={() => void sendMessage(suggestion.prompt)}
                    className="group flex items-start gap-3 rounded-2xl border border-line bg-surface/80 p-3.5 text-left shadow-sm transition duration-200 hover:-translate-y-0.5 hover:border-aether/35 hover:shadow-soft focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-aether/35"
                  >
                    <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-aether-soft text-aether transition group-hover:bg-aether group-hover:text-white">
                      <suggestion.icon className="h-4 w-4" aria-hidden="true" />
                    </span>
                    <span className="min-w-0">
                      <span className="block text-sm font-semibold text-ink">
                        {suggestion.title}
                      </span>
                      <span className="mt-0.5 block text-xs leading-relaxed text-ink/55">
                        {suggestion.prompt}
                      </span>
                    </span>
                  </button>
                ))}
              </div>

              <p className="mt-5 text-xs text-ink/45">
                Powered by Groq/Gemini when configured · Smart Mode fallback always available
              </p>
            </div>
          ) : (
            messages.map((msg) => (
              <div
                key={msg.id}
                className={`animate-rise flex items-start gap-2.5 sm:gap-3 ${
                  msg.role === "user" ? "justify-end" : "justify-start"
                }`}
              >
                {msg.role === "bot" && (
                  <div
                    className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-aether-soft text-aether ring-1 ring-aether/15"
                    aria-hidden="true"
                  >
                    <Sparkles className="h-4 w-4" />
                  </div>
                )}

                <div
                  className={`flex max-w-[86%] flex-col sm:max-w-[78%] ${
                    msg.role === "user" ? "items-end" : "items-start"
                  }`}
                >
                  <div
                    className={`max-w-full break-words px-4 py-3 text-[15px] leading-relaxed ${
                      msg.role === "user"
                        ? "whitespace-pre-wrap rounded-2xl rounded-br-md bg-gradient-to-br from-[#2f2c73] to-[#1c1b3a] text-white shadow-soft"
                        : "rounded-2xl rounded-bl-md border border-line bg-surface/95 text-ink/90 shadow-sm"
                    }`}
                  >
                    {msg.role === "bot" ? (
                      msg.content ? (
                        <>
                          <AssistantMarkdown text={msg.content} />
                          {streamingId === msg.id && (
                            <span
                              className="mt-0.5 inline-block h-3.5 w-[2px] animate-pulse rounded-full bg-aether align-middle"
                              aria-hidden="true"
                            />
                          )}
                        </>
                      ) : (
                        <TypingIndicator />
                      )
                    ) : (
                      msg.content
                    )}
                  </div>
                  <span className="mt-1.5 px-1 text-[10.5px] font-medium text-ink/40">
                    {msg.role === "user" ? "You" : "AetherChat"} · {msg.createdAt}
                  </span>
                </div>

                {msg.role === "user" && (
                  <div
                    className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-line bg-white text-aether shadow-sm"
                    aria-hidden="true"
                  >
                    <User className="h-4 w-4" />
                  </div>
                )}
              </div>
            ))
          )}
          <div ref={messagesEndRef} />
        </div>
      </section>

      <footer className="shrink-0 border-t border-line/80 bg-surface/85 backdrop-blur-xl">
        <div className="mx-auto w-full max-w-3xl px-4 pb-4 pt-3 sm:px-6 sm:pb-5">
          <div className="no-scrollbar -mx-1 mb-2.5 flex gap-2 overflow-x-auto px-1 pb-0.5 sm:flex-wrap sm:overflow-visible">
            {QUICK_PROMPTS.map((prompt) => (
              <button
                key={prompt}
                type="button"
                onClick={() => void sendMessage(prompt)}
                disabled={isLoading}
                className="shrink-0 whitespace-nowrap rounded-full border border-aether/20 bg-aether-soft/60 px-3 py-1.5 text-xs font-medium text-aether-dark transition hover:border-aether/45 hover:bg-aether-soft focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-aether/35 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {prompt}
              </button>
            ))}
          </div>

          <form onSubmit={handleSubmit} className="flex items-end gap-2">
            <label htmlFor="chat-input" className="sr-only">
              Message AetherChat
            </label>
            <textarea
              id="chat-input"
              ref={textareaRef}
              rows={1}
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask AetherChat anything..."
              disabled={isLoading}
              className="max-h-40 min-h-[52px] min-w-0 flex-1 resize-none overflow-y-hidden rounded-2xl border border-line bg-white px-4 py-3.5 text-base leading-relaxed text-ink shadow-sm outline-none transition placeholder:text-ink/35 focus:border-aether/50 focus:ring-2 focus:ring-aether/15 disabled:cursor-not-allowed disabled:bg-white/60 sm:text-[15px]"
            />
            <button
              type="submit"
              disabled={isLoading || !input.trim()}
              aria-label="Send message"
              className="inline-flex h-[52px] shrink-0 items-center gap-2 rounded-2xl bg-aether px-4 text-sm font-semibold text-white shadow-soft transition hover:bg-aether-dark active:scale-[0.97] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-aether/40 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:bg-aether/40 disabled:shadow-none sm:px-5"
            >
              {isLoading ? (
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              ) : (
                <Send className="h-4 w-4" aria-hidden="true" />
              )}
              <span className="hidden sm:inline">{isLoading ? "Sending" : "Send"}</span>
            </button>
          </form>

          <p className="mt-2 hidden text-center text-[11px] text-ink/40 sm:block">
            Press <kbd className="rounded border border-line bg-white px-1 py-0.5 font-sans">Enter</kbd>{" "}
            to send ·{" "}
            <kbd className="rounded border border-line bg-white px-1 py-0.5 font-sans">Shift</kbd> +{" "}
            <kbd className="rounded border border-line bg-white px-1 py-0.5 font-sans">Enter</kbd> for
            a new line
          </p>
        </div>
      </footer>
    </div>
  );
}

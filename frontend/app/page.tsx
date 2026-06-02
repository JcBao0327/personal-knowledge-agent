"use client";

import { useEffect, useRef, useState } from "react";
import { Send } from "lucide-react";
import FileUpload from "./components/FileUpload";

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: "ai",
      content:
        "Hi, I am your Personal Knowledge Agent. How can I help you today?",
    },
  ]);

  const [input, setInput] = useState("");
  const [darkMode, setDarkMode] = useState(true);
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [sessions, setSessions] = useState<Session[]>([]);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  useEffect(() => {
    loadSessions();
  }, []);

  async function loadSessions() {
    try {
      const res = await fetch("http://127.0.0.1:8000/sessions");
      const data = await res.json();

      if (data.success) {
        setSessions(data.sessions);
      }
    } catch (error) {
      console.error("Failed to load sessions", error);
    }
  }
  async function loadHistory(selectedSessionId: string) {
    try {
      const res = await fetch(
        `http://127.0.0.1:8000/history/${selectedSessionId}`,
      );

      const data = await res.json();
      console.log("CHAT RESPONSE:", data);

      if (data.success) {
        setSessionId(selectedSessionId);

        const historyMessages: Message[] = [];

        data.messages.forEach((item: any) => {
          historyMessages.push({
            role: "user",
            content: item.user_message,
          });

          historyMessages.push({
            role: "ai",
            content: item.ai_response,
          });
        });

        setMessages(historyMessages);
      }
    } catch (error) {
      console.error("Failed to load history", error);
    }
  }

  async function handleSend() {
    if (!input.trim() || loading) return;

    const userMessage = input.trim();

    setMessages((prev) => [...prev, { role: "user", content: userMessage }]);

    setInput("");
    setLoading(true);

    try {
      const res = await fetch("http://127.0.0.1:8000/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          message: userMessage,
          session_id: sessionId,
        }),
      });

      const data = await res.json();

      setMessages((prev) => [
        ...prev,
        {
          role: "ai",
          content:
            data.ai_response ||
            data.response ||
            "I couldn't find relevant information in your uploaded documents. Can you please provide more details or ask something else?",
        },
      ]);
      loadSessions();
    } catch (error) {
      setMessages((prev) => [
        ...prev,
        {
          role: "ai",
          content:
            "Something went wrong. Please check if the backend is running.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main
      className={`flex h-screen overflow-hidden transition-colors ${
        darkMode ? "bg-zinc-950 text-zinc-100" : "bg-zinc-100 text-zinc-900"
      }`}
    >
      <aside
        className={`hidden w-64 shrink-0 border-r p-5 md:block ${
          darkMode ? "border-zinc-800 bg-zinc-900" : "border-zinc-200 bg-white"
        }`}
      >
        <h1 className="text-xl font-bold">Knowledge Agent</h1>
        <p className="mt-2 text-sm text-gray-500">Personal AI assistant</p>

        <button
          onClick={() => setDarkMode(!darkMode)}
          className="mt-4 rounded-xl bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-500"
        >
          {darkMode ? "Light Mode" : "Dark Mode"}
        </button>

        <FileUpload />

        <button
          onClick={() => {
            setSessionId(null);
            setMessages([
              {
                role: "ai",
                content:
                  "Hi, I am your Personal Knowledge Agent. How can I help you today?",
              },
            ]);
          }}
          className={"mt-8"}
        >
          New Chat
        </button>

        <button
          onClick={() => {
            setSessionId(null);
            setMessages([
              {
                role: "ai",
                content:
                  "Hi, I am your Personal Knowledge Agent. How can I help you today?",
              },
            ]);
          }}
          className={"mt-8"}
        >
          New Chat
        </button>

        <div className="mt-8">
          <p className="mb-3 text-sm font-semibold text-gray-500">
            Chat History
          </p>

          <div className="space-y-2">
            {sessions.map((session) => (
              <button
                key={session.session_id}
                onClick={() => loadHistory(session.session_id)}
                className={`w-full rounded-2xl px-3 py-3 text-left text-sm transition ${
                  sessionId === session.session_id
                    ? "bg-zinc-700 text-white"
                    : "bg-zinc-800 text-zinc-300 hover:bg-zinc-700"
                }`}
              >
                <div className="truncate">
                  {session.title || "Untitled Chat"}
                </div>
              </button>
            ))}
          </div>
        </div>
      </aside>

      <section className="flex flex-1 flex-col">
        <header
          className={`border-b px-6 py-4 ${
            darkMode
              ? "border-zinc-800 bg-zinc-950"
              : "border-zinc-200 bg-white"
          }`}
        >
          <h2 className="text-lg font-semibold">Chat</h2>
        </header>

        <div className="flex-1 overflow-y-auto px-4 py-6">
          <div className="mx-auto max-w-3xl space-y-4">
            {messages.map((msg, index) => (
              <div
                key={index}
                className={`flex ${
                  msg.role === "user" ? "justify-end" : "justify-start"
                }`}
              >
                <div
                  className={`max-w-[78%] rounded-3xl px-5 py-3 text-sm leading-7 shadow-md transition-all ${
                    msg.role === "user"
                      ? "bg-blue-600 text-white"
                      : darkMode
                        ? "border border-zinc-700 bg-zinc-800 text-zinc-100"
                        : "border border-zinc-200 bg-white text-zinc-900"
                  }`}
                >
                  {msg.content}
                </div>
              </div>
            ))}

            {loading && (
              <div className="flex justify-start">
                <div className="rounded-2xl bg-white px-4 py-3 text-sm text-gray-500 shadow-sm">
                  <span className="animate-pulse">AI is thinking...</span>
                </div>
              </div>
            )}

            <div ref={bottomRef} />
          </div>
        </div>

        <footer
          className={`border-t p-4 ${
            darkMode
              ? "border-zinc-800 bg-zinc-950"
              : "border-zinc-200 bg-white"
          }`}
        >
          <div className="mx-auto flex max-w-3xl gap-3">
            <input
              className={`flex-1 rounded-2xl border px-4 py-3 outline-none transition ${
                darkMode
                  ? "border-zinc-700 bg-zinc-900 text-zinc-100 placeholder:text-zinc-500 focus:border-blue-500"
                  : "border-zinc-300 bg-white text-zinc-900 placeholder:text-zinc-400 focus:border-blue-500"
              }`}
              placeholder="Type your message..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") handleSend();
              }}
            />

            <button
              onClick={handleSend}
              disabled={loading}
              className="flex items-center gap-2 rounded-2xl bg-blue-600 px-5 py-3 text-white hover:bg-blue-500 disabled:opacity-50"
            >
              <Send size={18} />
              Send
            </button>
          </div>
        </footer>
      </section>
    </main>
  );
}

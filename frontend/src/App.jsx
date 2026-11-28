import { useState, useRef, useEffect } from "react";
import { Excalidraw, convertToExcalidrawElements } from "@excalidraw/excalidraw";
import "@excalidraw/excalidraw/index.css";
import "./App.css"; // بعد از CSS اکسکالیدرا

// تبدیل diagram بک‌اند به عناصر Excalidraw (بدون تغییر)
function toElements(diagram) {
  const byId = Object.fromEntries(diagram.nodes.map((n) => [n.id, n]));

  const shapes = diagram.nodes.map((n) => ({
    type: n.shape || "rectangle",
    id: String(n.id),
    x: n.x, y: n.y, width: n.width, height: n.height,
    label: { text: n.label },
  }));

  const arrows = diagram.edges
    .filter((e) => byId[e.source] && byId[e.target])
    .map((e) => {
      const s = byId[e.source], t = byId[e.target];
      const sx = s.x + s.width / 2, sy = s.y + s.height / 2;
      const tx = t.x + t.width / 2, ty = t.y + t.height / 2;
      return {
        type: "arrow",
        x: sx, y: sy, width: tx - sx, height: ty - sy,
        start: { id: String(e.source) },
        end: { id: String(e.target) },
        endArrowhead: "arrow",
        ...(e.label ? { label: { text: e.label } } : {}),
      };
    });

  return convertToExcalidrawElements([...shapes, ...arrows]);
}

export default function App() {
  const [api, setApi] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [diagram, setDiagram] = useState(null);
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  // اسکرول خودکار به آخرین پیام
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function send() {
    const text = input.trim();
    if (!text || loading) return;

    // فقط پیام‌های واقعی به بک‌اند می‌روند، نه پیام‌های خطا
    const history = [...messages.filter((m) => !m.error), { role: "user", content: text }];
    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setInput("");
    setLoading(true);

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: history, current_diagram: diagram }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}: ${await res.text()}`);
      const data = await res.json();

      if (data.diagram) {
        setDiagram(data.diagram);
        api?.updateScene({ elements: toElements(data.diagram) });
        api?.scrollToContent(undefined, { fitToContent: true });
      }
      setMessages((prev) => [...prev, { role: "assistant", content: data.reply }]);
    } catch (e) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "❌ " + e.message, error: true },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e) {
    e.preventDefault();
    send();
  }

  function handleKeyDown(e) {
    // Enter = ارسال، Shift+Enter = خط جدید
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      send();
    }
  }

  return (
    <div className="app">
      <div className="canvas-area">
        <Excalidraw excalidrawAPI={setApi} />
      </div>

      <aside className="chat-panel">
        <header className="chat-header">
          <span className="status-dot" />
          <h1>دستیار رسم نمودار</h1>
        </header>

        <div className="messages">
          {messages.length === 0 && (
            <div className="empty-state">
              نموداری که می‌خواهید را توصیف کنید ✏️
              <br />
              مثلاً: draw a path from A to B to C
            </div>
          )}

          {messages.map((m, i) => (
            <div
              key={i}
              dir="auto"
              className={`message ${m.error ? "error" : m.role}`}
            >
              {m.content}
            </div>
          ))}

          {loading && (
            <div className="message assistant">
              <span className="typing"><span /><span /><span /></span>
            </div>
          )}

          <div ref={bottomRef} />
        </div>

        <form className="chat-input" onSubmit={handleSubmit}>
          <textarea
            rows={1}
            dir="auto"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="مثلاً: یک فلوچارت ورود کاربر بکش"
          />
          <button type="submit" disabled={loading || !input.trim()}>
            ارسال
          </button>
        </form>
      </aside>
    </div>
  );
}
const $ = (id) => document.getElementById(id);
const history = [];
let mode = "hybrid";
const chatBox = $("chat");

function show(text, who) {
  const p = document.createElement("p");
  p.className = "msg " + who;
  p.textContent = text;
  chatBox.append(p);
  chatBox.scrollTop = chatBox.scrollHeight;
  return p;
}

async function post(url, options) {
  const res = await fetch(url, { method: "POST", ...options });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Request failed");
  return data;
}

$("ask").addEventListener("submit", async (e) => {
  e.preventDefault();
  const message = $("question").value.trim();
  const button = e.target.querySelector("button");
  if (!message || button.disabled) return;
  show(message, "me");
  $("question").value = "";
  button.disabled = true;
  const reply = show("Thinking...", "bot");
  try {
    const data = await post("/chat", {
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, mode, history: history.slice(-6) }),
    });
    reply.textContent = data.answer;
    const tag = document.createElement("small");
    tag.textContent = "Answered " + data.used;
    reply.append(tag);
    history.push({ role: "user", content: message }, { role: "assistant", content: data.answer });
  } catch (err) {
    reply.textContent = err.message;
  }
  button.disabled = false;
  chatBox.scrollTop = chatBox.scrollHeight;
});

document.querySelectorAll("#modes button").forEach((button) => {
  button.addEventListener("click", () => {
    mode = button.dataset.mode;
    document.querySelectorAll("#modes button").forEach((b) => b.classList.toggle("active", b === button));
  });
});

$("file").addEventListener("change", async () => {
  const file = $("file").files[0];
  if (!file) return;
  const note = show("Uploading " + file.name + "...", "bot");
  const body = new FormData();
  body.append("file", file);
  try {
    const data = await post("/teach", { body });
    note.textContent = `${file.name} saved (${data.added} chunks).`;
  } catch (err) {
    note.textContent = err.message;
  }
  $("file").value = "";
});

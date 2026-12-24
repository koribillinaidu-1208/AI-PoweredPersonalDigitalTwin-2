from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

load_dotenv()
import llm
import rag

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024


@app.get("/")
def home():
    return render_template("index.html")


NOT_FOUND = "I could not find that in your documents."


def prompt(rules, context, question, history=()):
    return [{"role": "system", "content": f"{rules}\nDOCUMENTS:\n{context}"},
            *history, {"role": "user", "content": question}]


def from_documents(context, question):
    """Local model, documents only. Returns None if the answer is not there."""
    if not context:
        return None
    rules = ("Answer using only the DOCUMENTS below. Read all of them. If anything in them relates to "
             "the question, answer with it. In a resume, the name is usually the first line and projects "
             "are listed with titles and bullet points. Reply NOT_FOUND only if nothing is related.")
    answer = llm.offline(prompt(rules, context, question))
    # Small models write NOT_FOUND in many ways, so compare letters only
    letters = "".join(ch for ch in answer.upper() if ch.isalpha())
    return None if "NOTFOUND" in letters else answer


def said_not_found(answer):
    return "NOTFOUND" in "".join(ch for ch in answer.upper() if ch.isalpha())


def from_online(context, question, history=(), rules_extra=""):
    """Cloud model with web search."""
    profile = (rag.DATA / "profile.txt").read_text(encoding="utf-8")
    rules = (f"You are the user's digital twin. Style:\n{profile}\n"
             "Never invent personal facts. Write plain text without ** or #. "
             "Do not write headings such as 'From your documents'. " + rules_extra)
    return llm.online(prompt(rules, context, question, history))


def cloud_from_documents(context, question):
    """Cloud model, documents only, no web search. None if the answer is not there."""
    if not context:
        return None
    rules = ("Answer using only the DOCUMENTS below. Do not use your own knowledge. "
             "Project names may be written with different spacing or capitals. "
             "If the DOCUMENTS do not contain the answer, reply with exactly NOT_FOUND.")
    reply = llm.online(prompt(rules, context, question), web=False)
    return None if said_not_found(reply) else reply


def online_answer(context, question, history):
    """Code, not the model, decides whether the documents are mentioned."""
    found = cloud_from_documents(context, question)  # step 1
    if not found:  # step 2a: not in the documents, so do not send them at all
        return from_online("", question, history), "from online"
    extra = from_online("", question, history,  # step 2b: add to the document answer
                        "The user's documents gave this answer:\n" + found +
                        "\nAdd only brief, useful extra information. Do not repeat it.")
    return (f"From your documents:\n{found}\n\nAdditional information:\n{extra}",
            "from documents and online")


@app.post("/chat")
def chat():
    data = request.get_json(silent=True) or {}
    question = str(data.get("message", "")).strip()
    mode = data.get("mode", "hybrid")
    if not question:
        return jsonify(error="Type a question first."), 400
    context = "\n\n".join(rag.search(question))
    try:
        if mode == "online":
            answer, used = online_answer(context, question, data.get("history", [])[-6:])
            return jsonify(answer=answer.replace("**", ""), used=used)
        if mode == "offline":
            return jsonify(answer=from_documents(context, question) or NOT_FOUND,
                           used="from your documents")
        # hybrid: check the database first, then go online
        try:
            answer = from_documents(context, question)
        except Exception as e:
            print("Local model failed:", e)
            answer = None
        if answer:
            return jsonify(answer=answer, used="from your documents")
        # the small local model can miss things, so check the documents once more
        answer = cloud_from_documents(context, question)
        if answer:
            return jsonify(answer=answer.replace("**", ""), used="from your documents")
        return jsonify(answer=from_online("", question), used="from online")
    except Exception as e:
        print("Model error:", e)
        need = "Ollama is running" if mode == "offline" else "your internet and API key"
        return jsonify(error=f"Could not get an answer. Check {need}."), 503


@app.post("/teach")
def teach():
    file = request.files.get("file")
    if file and file.filename:
        if not file.filename.lower().endswith((".txt", ".md", ".pdf")):
            return jsonify(error="Only .txt, .md or .pdf files are supported."), 400
        try:
            text = rag.read_text(file.filename, file.stream)
        except Exception:
            return jsonify(error="Could not read that file. It may be damaged or password protected."), 400
    else:
        text = request.form.get("text", "")
    if not text.strip():
        return jsonify(error="No text found. Scanned (image) PDFs are not supported."), 400
    name = file.filename if file and file.filename else None
    return jsonify(added=rag.remember(text.strip(), name))


if __name__ == "__main__":
    print("Open http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000)
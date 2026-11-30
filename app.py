"""
app.py - Gradio web app for the Course Q&A RAG system.
Loads the ChromaDB index built by the notebook (builds it if missing), the embedding model and the
local LLM, then answers student questions with source attribution.
Run:  python app.py   (or double-click run_app.bat)  -> open http://127.0.0.1:7860
"""
import json
import gradio as gr

import rag_utils as ru

# ---------------------------------------------------------------- load everything once at start-up
print("Loading embedding model:", ru.EMBED_MODEL)
embedder = ru.Embedder()
collection = ru.get_collection()
if collection.count() == 0:                                  # first run without the notebook
    print("Vector DB empty -> building it from data/courses ...")
    chunks = ru.chunk_documents(ru.clean_documents(ru.load_course_files()))
    collection = ru.build_index(chunks, embedder)
print("Chunks in vector DB:", collection.count())
print("Loading LLM:", ru.LLM_MODEL)
llm = ru.LocalLLM()

titles = json.loads((ru.DATA_DIR / "courses.json").read_text())
COURSE_CHOICES = ["All courses"] + list(titles)


def ask(question, course, k):
    if not question or not question.strip():
        return "Please type a question.", "", ""
    result = ru.answer_question(question, collection, embedder, llm, k=int(k), course=course)
    sources = "\n".join(f"- {s}" for s in result["sources"]) or "_No relevant passages found._"
    chunks = "\n\n---\n\n".join(f"**[{i}]** {h['text']}" for i, h in enumerate(result["hits"], 1))
    return result["answer"], sources, chunks or "_Nothing retrieved above the similarity threshold._"


with gr.Blocks(title="Course Q&A Assistant") as demo:
    gr.Markdown("# Course Q&A Assistant (RAG)\n"
                "Ask about **" + "**, **".join(f"{c} {t}" for c, t in titles.items()) + "**. "
                "Answers come only from the course materials (PDF syllabus, DOCX lecture notes, "
                "CSV schedule, TXT FAQ) and list their sources.")
    with gr.Row():
        course = gr.Dropdown(COURSE_CHOICES, value="All courses", label="Course")
        k = gr.Slider(1, 8, value=ru.TOP_K, step=1, label="Passages to retrieve (top-k)")
    question = gr.Textbox(lines=2, label="Your question", placeholder="e.g. What is the late submission policy?")
    btn = gr.Button("Ask", variant="primary")
    answer = gr.Markdown(label="Answer")
    gr.Markdown("### Sources")
    sources = gr.Markdown()
    with gr.Accordion("Retrieved passages (what the LLM saw)", open=False):
        passages = gr.Markdown()

    btn.click(ask, [question, course, k], [answer, sources, passages])
    question.submit(ask, [question, course, k], [answer, sources, passages])
    gr.Examples([["What is the late submission policy?", "PY101"],
                 ["When is the midterm exam?", "ML301"],
                 ["Is there a final exam?", "DA201"],
                 ["What is the difference between overfitting and underfitting?", "All courses"],
                 ["How do I fill missing values in pandas?", "All courses"],
                 ["Who won the 2022 World Cup?", "All courses"]],
                inputs=[question, course])

if __name__ == "__main__":
    demo.launch(inbrowser=True)

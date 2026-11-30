# Course Q&A RAG System

A Retrieval-Augmented Generation (RAG) assistant that answers student questions using **only** the course materials, and shows where every answer came from (course | file | page, section or row).

Three courses (Python, Pandas, Machine Learning), each with a PDF syllabus, DOCX lecture notes, CSV schedule and TXT FAQ, are loaded, cleaned, chunked, embedded and stored in a ChromaDB vector database. A local LLM (Qwen2.5-1.5B-Instruct, no API key) writes the answer from the retrieved passages, and a Gradio app puts it all behind one text box.

![Pipeline](images/1_pipeline.png)

## Results

Real run on an RTX 3060 Ti:

| Question (course filter) | Answer | Top source (similarity) |
|---|---|---|
| What is the late submission policy? (PY101) | Late work loses 10% per day, up to 3 days, then zero | `syllabus.pdf` page 2 (0.75) |
| When is the midterm and what does it cover? (ML301) | Week 6, covers weeks 1-5 | `schedule.csv` row 6 (0.70) |
| Is there a final exam? (DA201) | No; the capstone report is 40% of the grade | `faq.txt` (0.62) |
| Overfitting vs underfitting? (all courses) | Correct explanation from the lecture notes | `lecture_notes.docx` Lecture 3 (0.82) |
| Can I work in a team on the final project? (PY101) | Yes, teams of up to 2 | `faq.txt` (0.63) |
| Who won the 2022 World Cup? (all courses) | "I couldn't find this in the course materials." | none, best score 0.475 |

Answers take about 0.5-1.5 s once the models are loaded.

![Retrieval threshold](images/2_retrieval_threshold.png)

Notes:
- Course questions matched their source at 0.68-0.82 cosine similarity. The off-topic question peaked at 0.475, so a 0.55 cutoff separates them cleanly. Below the cutoff the LLM is never called, which stops it from guessing.
- Most of the quality comes from retrieval. Once the right passage is found, a 1.5B model answers correctly.
- The model often skips the inline `[1]` citations the prompt asks for, so sources are attached by the code instead of trusting the model to write them.

## How it works

1. **Load**: one loader per file type. PDF → one document per page, DOCX → one per heading section, CSV → one per row written as a sentence, TXT → whole file. Every document keeps its course, file name and location. 65 documents.
2. **Clean**: lines repeated on most PDF pages (headers/footers) are removed, hyphenated line breaks re-joined, spaces collapsed.
3. **Chunk**: paragraph-aware chunks of at most 800 characters with 150 characters of overlap. A `[course - title | file | location]` header is written into each chunk so course codes in a question match the right course. 70 chunks.
4. **Embed + store**: `BAAI/bge-small-en-v1.5` (384-dim, normalized) vectors in a persistent ChromaDB collection using cosine distance.
5. **Retrieve**: the question is embedded with bge's query instruction, top-4 chunks are returned, optionally filtered to one course.
6. **Generate**: chunks below 0.55 similarity are dropped; the rest are numbered and passed to `Qwen/Qwen2.5-1.5B-Instruct` with a system prompt that allows only the given passages and asks it to say "I couldn't find this in the course materials." otherwise. Greedy decoding.
7. **App**: Gradio with a course dropdown, top-k slider, answer, sources and the passages the LLM saw.

![Gradio app](images/3_gradio_app.png)

## Files

| File | What it is |
|---|---|
| `rag_course_qa.ipynb` | the full notebook with outputs, one section per step |
| `rag_utils.py` | the whole pipeline: loaders, cleaning, chunking, embedder, ChromaDB, retriever, LLM, `answer_question` |
| `app.py` | Gradio app |
| `make_course_materials.py` | generates the 3 courses' PDF/DOCX/CSV/TXT files |
| `data/courses/` | the generated course materials + `courses.json` (code → title) |

## Run it

```
pip install -r requirements.txt
jupyter notebook rag_course_qa.ipynb   # builds the vector DB and shows every step
python app.py                          # opens http://127.0.0.1:7860
```

The first run downloads bge-small (~130 MB) and Qwen2.5-1.5B (~3.1 GB) from Hugging Face. `app.py` builds the vector database itself if the notebook wasn't run. A GPU is recommended; on CPU the LLM is much slower.

To add a course: create `data/courses/<CODE>/`, drop in PDF/DOCX/CSV/TXT files, add `"<CODE>": "<title>"` to `courses.json`, and delete `vector_db/` so it's rebuilt.

## Limitations

- The course materials are generated sample data, not a real university's.
- A 1.5B model sometimes shortens answers (for example, it left out the one-time 48-hour extension in the late-policy answer).
- The 0.55 threshold was set from a handful of test questions; a larger question set would tune it better.

Built as part of the Instant Software Solutions AI & Data Analysis training.

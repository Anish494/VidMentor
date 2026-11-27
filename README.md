# VidMentor
 
**Chat with any YouTube video.** VidMentor is a Chrome extension that answers your questions about the video you're watching, with citations. Click a citation and the video jumps to that exact moment.
  
## Features
 
- Ask questions about a YouTube video and get answers based only on its transcript
- Clickable citations that jump the video to the exact moment
- Follow-up questions like "why does that matter?" that work without repeating the context
- Honest "I couldn't find this in the video" replies instead of made-up answers
- Chat history saved per video, so your conversation is still there when you come back
- Each video is indexed once, in the background, with progress shown in the side panel
## How it works
 
VidMentor works in two stages: **prepare the video once**, then **answer questions** as often as you like.
 
### Stage 1: Prepare the video (happens once per video)
 
```mermaid
flowchart LR
    A[YouTube video] --> B[Get the transcript]
    B --> C[Cut it into small pieces]
    C --> D[Turn each piece into numbers]
    D --> E[(Save in ChromaDB)]
```
 
1. **Get the transcript.** The captions of the video are downloaded as text.
2. **Cut it into small pieces.** A 2-hour transcript is too long to read at once, so it is split into short, overlapping pieces called *chunks*. Each chunk remembers the time it starts in the video.
3. **Turn each piece into numbers.** An embedding model converts each chunk into a list of numbers that captures its meaning. Chunks about similar topics get similar numbers.
4. **Save them.** The chunks and their numbers are stored in a vector database (ChromaDB), separately for each video.
### Stage 2: Answer a question
 
```mermaid
flowchart LR
    Q[Your question] --> R[Find the most<br/>relevant pieces]
    R --> P[Send them to the AI<br/>with strict rules]
    P --> A[Answer with citations]
    A --> L[Click a citation:<br/>video jumps to that moment]
```
 
1. **Understand the question.** If it is a follow-up like "why does that matter?", it is first rewritten into a full question using your last few messages.
2. **Find the relevant pieces.** The question is turned into numbers too, and ChromaDB returns the 6 chunks whose meaning is closest.
3. **Ask the AI, with rules.** Those chunks go to the Gemini model together with instructions: *use only these excerpts, cite them, and say "I couldn't find this" if the answer isn't there.*
4. **Show the answer with citations.** The AI writes citation numbers like [1]. The app matches each number to the real chunk and its timestamp, so the video can jump to that moment. The AI never writes timestamps itself, so they can't be made up.
## Tech stack
 
### The AI pipeline (RAG)
 
| Concept | What it does in VidMentor | Tool |
|---|---|---|
| **Model** | Writes the final answer | Google Gemini via LangChain (`ChatGoogleGenerativeAI`) |
| **Prompt** | Rules that force grounded, cited answers and a "couldn't find" reply for off-topic questions | System prompt written for this project |
| **Document loader** | Fetches the video's captions as text | `youtube-transcript-api` |
| **Text splitter** | Cuts the transcript into overlapping chunks with start and end times | Custom chunking code |
| **Embeddings** | Turns chunks and questions into numbers that capture meaning | Gemini Embedding via LangChain (`GoogleGenerativeAIEmbeddings`) |
| **Vector store** | Stores the chunks and numbers, separately for each video | ChromaDB |
| **Retriever** | Finds the 6 chunks closest in meaning to the question | Similarity search in ChromaDB |
| **Chain** | Question, then retrieve, then prompt, then answer | Plain Python functions |
| **Output parser** | Reads citation numbers like [1] and links them to real chunks and timestamps | Custom citation parser |
 
### Making it work as a chatbot in the browser
 
| Part | What it does in VidMentor | Tool |
|---|---|---|
| **Chat memory** | Keeps the last few messages and rewrites follow-up questions into standalone ones | Custom follow-up rewriting, with history saved per video in the browser |
| **Backend API** | Lets the extension index videos and ask questions | FastAPI |
| **Background jobs** | Indexes long videos without freezing the panel, with progress checks | FastAPI background tasks |
| **Browser extension** | The side panel, the chat bubbles, and the clickable citations that jump the video | Chrome Extension (Manifest V3, side panel), HTML, CSS, JavaScript |
 
## Getting started
 
### Requirements
 
- Python 3.11
- Google Chrome (a recent version with side panel support)
- A free Gemini API key from [Google AI Studio](https://aistudio.google.com)
### 1. Install the backend
 
```bash
git clone <your-repo-url>
cd <repo-folder>
python -m venv .venv
 
# Windows
.venv\Scripts\activate
# macOS / Linux
# source .venv/bin/activate
 
cd backend
pip install -r requirements.txt
```
 
### 2. Add your API key
 
Copy `backend/.env.example` to `backend/.env` and fill in your values:
 
```
GOOGLE_API_KEY=your_key_here
CHAT_MODEL=the_gemini_model_code
```
 
`CHAT_MODEL` is the model code from Google's models page (for example, a Flash or Flash-Lite model). Model names change over time, which is why it is a setting and not hardcoded. The `.env` file is ignored by Git, so your key stays private. Never commit it.
 
### 3. Start the backend
 
From the `backend` folder:
 
```bash
python -m uvicorn app.main:app --reload
```
 
The server runs at `http://127.0.0.1:8000`. Open `http://127.0.0.1:8000/health` in your browser to confirm it is running, and `http://127.0.0.1:8000/docs` to see the auto-generated API documentation.
 
### 4. Load the extension
 
1. Open `chrome://extensions` in Chrome.
2. Turn on **Developer mode** (top right).
3. Click **Load unpacked** and select the `extension` folder of this project.
4. Pin VidMentor to the toolbar so it is easy to find.
### 5. Use it
 
1. Open a YouTube video that has captions.
2. Click the VidMentor icon to open the side panel.
3. Click **Index video** and wait until it finishes (a long video takes about two minutes the first time).
4. Ask a question. Click any citation to jump the video to that moment.
### Troubleshooting
 
| Problem | Likely cause |
|---|---|
| "Can't reach the server" | The backend is not running. Start it (step 3). |
| "No captions" or the video can't be indexed | The video has captions disabled or unavailable |
| Errors mentioning 429 or 503 | The free Gemini tier is busy or rate-limited. Wait a minute and try again. |
| "Model not found" error | Check that `CHAT_MODEL` is a valid model code from Google's models page |
 
## API
 
| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/videos/index` | Start indexing a video in the background |
| `GET` | `/videos/{video_id}/status` | Check indexing progress |
| `POST` | `/videos/{video_id}/ask` | Ask a question about an indexed video |
| `GET` | `/health` | Check that the server is running |
 
## Project structure
 
```
backend/
  app/
    api/         HTTP routes (videos.py)
    core/        settings and expected errors
    services/    transcript, chunking, embeddings, vector store,
                 indexing, answering, citations, background jobs
    main.py      FastAPI app
extension/       Chrome side panel (manifest, background, popup html/css/js)
```
 
## Limitations
 
- **Runs locally.** The extension talks to a server on your own computer. Hosting it publicly would need per-user API keys, and YouTube often blocks transcript requests from cloud servers.
- **Needs captions.** Videos without captions can't be indexed.
- **Weak at whole-video summaries.** Only the 6 most relevant chunks are used, which can't represent a 2-hour video.
- **No speaker labels.** Captions don't say who is talking, so a sentence can be credited to the wrong person.
- **Citations are checked for existence, not truth.** The app confirms a cited number points to a real chunk, but you should still click through to verify important claims.
- **Chat history is only used to rewrite follow-up questions,** so requests like "summarize our chat" won't work.
- **Indexing jobs are kept in memory,** so a server restart forgets them. Videos that were already indexed stay saved, and indexing again simply skips them.
## About
 
Built by Anish, a final-year Computer Engineering student at Thapathali Campus, while learning GenAI and LangChain through the CampusX playlist. Agentic AI is next.
 
Feedback and suggestions are welcome.
 
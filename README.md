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
| **Document loader** | Fetches the video's captions as text | YouTube transcript library (add the package name) |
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

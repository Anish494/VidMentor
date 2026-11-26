const API = "http://127.0.0.1:8000";

const messageEl = document.getElementById("message");
const indexBtn = document.getElementById("index-btn");
const askSection = document.getElementById("ask-section");
const questionEl = document.getElementById("question");
const askBtn = document.getElementById("ask-btn");
const answerEl = document.getElementById("answer");
const sourcesEl = document.getElementById("sources");

let videoId = null;
let pollTimer = null;

function setMessage(text, isError = false) {
  messageEl.textContent = text;
  messageEl.className = isError ? "error" : "";
}

function getVideoId(urlString) {
  try {
    const url = new URL(urlString);
    if (url.hostname.endsWith("youtube.com") && url.pathname === "/watch") {
      return url.searchParams.get("v");
    }
    if (url.hostname === "youtu.be") {
      return url.pathname.slice(1) || null;
    }
  } catch {}
  return null;
}

function formatTime(seconds) {
  const s = Math.floor(seconds);
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = String(s % 60).padStart(2, "0");
  return h > 0 ? `${h}:${String(m).padStart(2, "0")}:${sec}` : `${m}:${sec}`;
}

function videoLink(start) {
  return `https://www.youtube.com/watch?v=${videoId}&t=${Math.floor(start)}s`;
}

// Calls the API. Returns { status, data }. Throws a readable Error if unreachable.
async function api(path, options) {
  let response;
  try {
    response = await fetch(API + path, options);
  } catch {
    throw new Error("Can't reach the server. Is uvicorn running?");
  }
  const data = await response.json().catch(() => ({}));
  return { status: response.status, data };
}

function showJob(job) {
  clearInterval(pollTimer);
  if (job.state === "running") {
    setMessage("Indexing… this can take a couple of minutes.");
    indexBtn.hidden = true;
    pollTimer = setInterval(checkStatus, 2000);
  } else if (job.state === "done") {
    setMessage("Ready. Ask a question.");
    indexBtn.hidden = true;
    askSection.hidden = false;
  } else {
    setMessage(`Indexing failed: ${job.error}`, true);
    indexBtn.hidden = false;
  }
}

async function checkStatus() {
  try {
    const { status, data } = await api(`/videos/${videoId}/status`);
    if (status === 404) {
      setMessage("This video isn't indexed yet.");
      indexBtn.hidden = false;
    } else if (status === 200) {
      showJob(data);
    } else {
      setMessage(data.detail || "Something went wrong.", true);
    }
  } catch (err) {
    clearInterval(pollTimer);
    setMessage(err.message, true);
  }
}

async function startIndexing() {
  indexBtn.hidden = true;
  try {
    const { status, data } = await api("/videos/index", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: `https://www.youtube.com/watch?v=${videoId}` }),
    });
    if (status === 202) {
      showJob(data);
    } else {
      setMessage(data.detail || "Could not start indexing.", true);
      indexBtn.hidden = false;
    }
  } catch (err) {
    setMessage(err.message, true);
    indexBtn.hidden = false;
  }
}

// Writes the answer as text, turning [n] markers into links to that source.
function renderAnswer(answer) {
  answerEl.textContent = "";
  sourcesEl.textContent = "";
  const byNumber = new Map(answer.sources.map((s) => [s.number, s]));

  answer.text.split(/(\[\d+\])/).forEach((part) => {
    const match = part.match(/^\[(\d+)\]$/);
    const source = match && byNumber.get(Number(match[1]));
    if (source) {
      const link = document.createElement("a");
      link.className = "cite";
      link.href = videoLink(source.start);
      link.target = "_blank";
      link.textContent = part;
      answerEl.appendChild(link);
    } else {
      answerEl.appendChild(document.createTextNode(part));
    }
  });

  answer.sources.forEach((source) => {
    const item = document.createElement("li");
    const link = document.createElement("a");
    link.href = videoLink(source.start);
    link.target = "_blank";
    link.textContent = `[${source.number}] ${formatTime(source.start)}–${formatTime(source.end)}`;
    item.appendChild(link);
    sourcesEl.appendChild(item);
  });
}

async function ask() {
  const question = questionEl.value.trim();
  if (!question) return;
  askBtn.disabled = true;
  setMessage("Thinking…");
  try {
    const { status, data } = await api(`/videos/${videoId}/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    if (status === 200) {
      setMessage("");
      renderAnswer(data);
    } else {
      const detail = Array.isArray(data.detail) ? "Invalid question." : data.detail;
      setMessage(detail || "Something went wrong.", true);
    }
  } catch (err) {
    setMessage(err.message, true);
  } finally {
    askBtn.disabled = false;
  }
}

async function init() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  videoId = tab && tab.url ? getVideoId(tab.url) : null;
  if (!videoId) {
    setMessage("Open a YouTube video, then click the icon again.");
    return;
  }
  setMessage("Checking…");
  checkStatus();
}

indexBtn.addEventListener("click", startIndexing);
askBtn.addEventListener("click", ask);
init();
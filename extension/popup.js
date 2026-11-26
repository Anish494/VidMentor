const API = "http://127.0.0.1:8000";
const MAX_TURNS = 50;

const messageEl = document.getElementById("message");
const indexBtn = document.getElementById("index-btn");
const askSection = document.getElementById("ask-section");
const questionEl = document.getElementById("question");
const askBtn = document.getElementById("ask-btn");
const chatEl = document.getElementById("chat");
const clearBtn = document.getElementById("clear-btn");

let videoId = null;
let tabId = null;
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

// Jump the video in the current tab. Returns true if it worked.
async function seekTo(seconds) {
  try {
    const [result] = await chrome.scripting.executeScript({
      target: { tabId },
      func: (t) => {
        const video = document.querySelector("video");
        if (!video) return false;
        video.currentTime = t;
        video.play();
        return true;
      },
      args: [seconds],
    });
    return result.result === true;
  } catch {
    return false;
  }
}

// Make a link seek in place; Ctrl/Cmd/Shift-click or a failure opens a new tab.
function wireSeek(link, start) {
  link.href = videoLink(start);
  link.target = "_blank";
  link.addEventListener("click", async (event) => {
    if (event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    const ok = await seekTo(start);
    if (!ok) window.open(link.href, "_blank");
  });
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

// ---------- indexing ----------

function showJob(job) {
  clearInterval(pollTimer);
  if (job.state === "running") {
    setMessage("Indexing… this can take a couple of minutes.");
    indexBtn.hidden = true;
    pollTimer = setInterval(checkStatus, 2000);
  } else if (job.state === "done") {
    setMessage("");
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

// ---------- chat bubbles ----------

function scrollToBottom(smooth = false) {
  chatEl.scrollTo({ top: chatEl.scrollHeight, behavior: smooth ? "smooth" : "auto" });
}

function addUserBubble(text) {
  const bubble = document.createElement("div");
  bubble.className = "msg me";
  bubble.textContent = text;
  chatEl.appendChild(bubble);
  return bubble;
}

function addTypingBubble() {
  const bubble = document.createElement("div");
  bubble.className = "msg bot typing";
  bubble.textContent = "Thinking…";
  chatEl.appendChild(bubble);
  return bubble;
}

// Answer text with [n] markers turned into seek links, plus a row of source chips.
function addAnswerBubble(answer) {
  const bubble = document.createElement("div");
  bubble.className = "msg bot";
  const byNumber = new Map(answer.sources.map((s) => [s.number, s]));

  answer.text.split(/(\[\d+\])/).forEach((part) => {
    const match = part.match(/^\[(\d+)\]$/);
    const source = match && byNumber.get(Number(match[1]));
    if (source) {
      const link = document.createElement("a");
      link.className = "cite";
      wireSeek(link, source.start);
      link.textContent = part;
      bubble.appendChild(link);
    } else {
      bubble.appendChild(document.createTextNode(part));
    }
  });
  chatEl.appendChild(bubble);

  if (answer.sources.length > 0) {
    const chips = document.createElement("div");
    chips.className = "chips";
    answer.sources.forEach((source) => {
      const chip = document.createElement("a");
      chip.className = "chip";
      wireSeek(chip, source.start);
      chip.textContent = `[${source.number}] ${formatTime(source.start)}`;
      chips.appendChild(chip);
    });
    chatEl.appendChild(chips);
  }
}

// ---------- saved history ----------

async function loadHistory(id) {
  const key = `chat:${id}`;
  return (await chrome.storage.local.get(key))[key] || [];
}

async function saveTurn(id, question, answer) {
  const history = await loadHistory(id);
  history.push({ question, answer });
  await chrome.storage.local.set({ [`chat:${id}`]: history.slice(-MAX_TURNS) });
}

async function restoreSaved() {
  const history = await loadHistory(videoId);
  history.forEach((turn) => {
    addUserBubble(turn.question);
    addAnswerBubble(turn.answer);
  });
  scrollToBottom();
    updateClearBtn();
}

// ---------- asking ----------

function resizeInput() {
  questionEl.style.height = "auto";
  questionEl.style.height = `${Math.min(questionEl.scrollHeight, 100)}px`;
}

async function ask() {
  const question = questionEl.value.trim();
  if (!question || askBtn.disabled) return;
  const askedAbout = videoId;

  const userBubble = addUserBubble(question);
  const typingBubble = addTypingBubble();
  questionEl.value = "";
  resizeInput();
  askBtn.disabled = true;
    clearBtn.disabled = true; // don't clear while an answer is on its way
  scrollToBottom(true);
  

  try {
    const history = (await loadHistory(askedAbout)).slice(-3).map((turn) => ({
      question: turn.question,
      answer: turn.answer.text.slice(0, 1500),
    }));
    const { status, data } = await api(`/videos/${askedAbout}/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, history }),
    });
    if (askedAbout !== videoId) return; // you switched videos meanwhile
    typingBubble.remove();
    if (status === 200) {
      addAnswerBubble(data);
      await saveTurn(askedAbout, question, data);
      scrollToBottom(true);
    } else {
      userBubble.remove();
      questionEl.value = question;
      resizeInput();
      const detail = Array.isArray(data.detail) ? "Invalid question." : data.detail;
      setMessage(detail || "Something went wrong.", true);
    }
  } catch (err) {
    if (askedAbout !== videoId) return;
    typingBubble.remove();
    userBubble.remove();
    questionEl.value = question;
    resizeInput();
    setMessage(err.message, true);
   } finally {
    askBtn.disabled = false;
    clearBtn.disabled = false;
    updateClearBtn();
  }
}

// ---------- startup and tab changes ----------


function updateClearBtn() {
  clearBtn.hidden = chatEl.children.length === 0;
}

async function clearChat() {
  if (!videoId || !confirm("Clear this chat? This can't be undone.")) return;
  await chrome.storage.local.remove(`chat:${videoId}`);
  chatEl.textContent = "";
  updateClearBtn();
}


function resetUi() {
  clearInterval(pollTimer);
  indexBtn.hidden = true;
  askSection.hidden = true;
  chatEl.textContent = "";
  questionEl.value = "";
  resizeInput();
    updateClearBtn();
}

// Runs when the panel opens and whenever the active tab or its URL changes.
async function init() {
  const [tab] = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
  tabId = tab ? tab.id : null;
  const newId = tab && tab.url ? getVideoId(tab.url) : null;
  if (newId !== null && newId === videoId) return; // same video: keep what's on screen

  videoId = newId;
  resetUi();
  if (!videoId) {
    setMessage("Open a YouTube video to use VidMentor.");
    return;
  }
  setMessage("Checking…");
  await checkStatus();
  await restoreSaved();
}

indexBtn.addEventListener("click", startIndexing);
askBtn.addEventListener("click", ask);
questionEl.addEventListener("input", resizeInput);
clearBtn.addEventListener("click", clearChat);
questionEl.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    ask();
  }
});
chrome.tabs.onActivated.addListener(init);
chrome.tabs.onUpdated.addListener((id, change, tab) => {
  if (tab.active && change.url) init();
});
init();
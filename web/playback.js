import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

let context;
let nextTime = 0;
let stopped = true;
const sources = new Set();
const button = document.createElement("button");
button.type = "button";
button.style.cssText = "position:fixed;bottom:32px;left:50%;transform:translateX(-50%);z-index:10000;background:#242629;color:white;border:1px solid #888;border-radius:8px;padding:10px 16px;cursor:pointer";

function updateButton() {
    if (!sources.size) {
        button.remove();
        return;
    }
    button.textContent = context.state === "running" ? "Stop Chotu audio" : "Play Chotu audio";
    if (!button.isConnected) document.body.append(button);
}

function stop() {
    stopped = true;
    for (const source of sources) source.stop();
    sources.clear();
    nextTime = 0;
    updateButton();
}

function unlock() {
    if (!context) {
        context = new AudioContext();
        context.onstatechange = updateButton;
    }
    if (context.state === "suspended") context.resume().catch(console.warn);
}

button.onclick = () => context.state === "running" ? stop() : unlock();

function play({ detail: { first, rate, pcm } }) {
    if (first) {
        stop();
        stopped = false;
        unlock();
    }
    if (stopped) return;
    const bytes = Uint8Array.from(atob(pcm), c => c.charCodeAt(0));
    const samples = new Float32Array(bytes.buffer);
    const buffer = context.createBuffer(1, samples.length, rate);
    buffer.copyToChannel(samples, 0);
    const source = context.createBufferSource();
    source.buffer = buffer;
    source.connect(context.destination);
    source.onended = () => {
        source.disconnect();
        sources.delete(source);
        updateButton();
    };
    sources.add(source);
    if (nextTime < context.currentTime || !nextTime) nextTime = context.currentTime + 0.04;
    source.start(nextTime);
    nextTime += buffer.duration;
    updateButton();
}

function prepare() {
    if (context?.state === "running") return;
    if (app.graph?._nodes?.some(node => node.type === "ChotuTTSSynthesize" &&
        node.widgets?.some(widget => widget.name === "live_playback" && widget.value))) unlock();
}

app.registerExtension({
    name: "Wakaura.ChotuTTS.Playback",
    setup() {
        window.addEventListener("pointerdown", prepare, true);
        window.addEventListener("keydown", prepare, true);
        api.addEventListener("chotu.audio", play);
        api.addEventListener("execution_interrupted", stop);
        api.addEventListener("execution_error", stop);
        api.addEventListener("reconnecting", stop);
    },
});

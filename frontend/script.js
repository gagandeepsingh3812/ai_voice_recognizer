const button = document.getElementById("startBtn");
const result = document.getElementById("result");
const statusText = document.getElementById("status");

let recorder;
let audioStream;
let listening = false;

button.onclick = async () => {
    if (!listening) {
        await startRecording();
    } else {
        stopRecording();
    }
};

async function startRecording() {
    try {
        listening = true;
        statusText.innerText = "Listening...";
        button.innerText = "⛔ Stop Listening";
        button.classList.add("stop");

        audioStream = await navigator.mediaDevices.getUserMedia({ audio: true });
        recorder = new MediaRecorder(audioStream);

        let chunks = [];

        recorder.ondataavailable = (e) => {
            chunks.push(e.data);
        };

        recorder.onstop = async () => {
            // Stop all audio tracks to release microphone
            audioStream.getTracks().forEach(track => track.stop());

            // Determine correct MIME type
            const mimeType = recorder.mimeType || "audio/webm";
            const blob = new Blob(chunks, { type: mimeType });

            if (blob.size === 0) {
                statusText.innerText = "Error: No audio recorded";
                button.innerText = "🎤 Start Listening";
                button.classList.remove("stop");
                listening = false;
                return;
            }

            statusText.innerText = "Processing...";
            await sendAudio(blob, mimeType);

            listening = false;
            button.innerText = "🎤 Start Listening";
            button.classList.remove("stop");
            chunks = [];
        };

        recorder.start();
    } catch (error) {
        console.error("Microphone error:", error);
        statusText.innerText = "Microphone access denied";
        listening = false;
        button.innerText = "🎤 Start Listening";
        button.classList.remove("stop");
    }
}

function stopRecording() {
    if (recorder && recorder.state !== "inactive") {
        recorder.stop();
    }
}

async function sendAudio(blob, mimeType) {
    const formData = new FormData();
    const filename = mimeType === "audio/mp4" ? "record.m4a" : "record.webm";
    formData.append("audio", blob, filename);

    try {
        const response = await fetch("http://127.0.0.1:5000/speech", {
            method: "POST",
            body: formData
        });

        if (!response.ok) {
            const errorData = await response.json();
            statusText.innerText = `Error: ${errorData.error || "Server error"}`;
            return;
        }

        const data = await response.json();

        if (data.text) {
            result.innerText = data.text;
            statusText.innerText = "Done";
        } else if (data.error) {
            statusText.innerText = `Error: ${data.error}`;
        } else {
            statusText.innerText = "Error processing audio";
        }
    } catch (error) {
        console.error("Fetch error:", error);
        statusText.innerText = "Server not responding";
    }
}
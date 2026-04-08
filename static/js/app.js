const $ = s => document.querySelector(s);
let selectedFile = null;

// ── File Selection ──────────────────────────────────────────────

$("#btn-browse").addEventListener("click", (e) => {
    e.stopPropagation();
    $("#file-input").click();
});

$("#upload-area").addEventListener("click", () => {
    if (!selectedFile) $("#file-input").click();
});

$("#file-input").addEventListener("change", (e) => {
    if (e.target.files.length) loadFile(e.target.files[0]);
});

// Drag & drop
const ua = $("#upload-area");
ua.addEventListener("dragover", (e) => { e.preventDefault(); ua.classList.add("dragover"); });
ua.addEventListener("dragleave", () => ua.classList.remove("dragover"));
ua.addEventListener("drop", (e) => {
    e.preventDefault();
    ua.classList.remove("dragover");
    if (e.dataTransfer.files.length) loadFile(e.dataTransfer.files[0]);
});

function loadFile(file) {
    selectedFile = file;
    const reader = new FileReader();
    reader.onload = (e) => {
        $("#preview-img").src = e.target.result;
        $(".upload-content").style.display = "none";
        $("#upload-preview").style.display = "flex";
    };
    reader.readAsDataURL(file);
}

// ── Clear ───────────────────────────────────────────────────────

$("#btn-clear").addEventListener("click", (e) => {
    e.stopPropagation();
    reset();
});

$("#btn-another").addEventListener("click", () => reset());

function reset() {
    selectedFile = null;
    $("#file-input").value = "";
    $(".upload-content").style.display = "block";
    $("#upload-preview").style.display = "none";
    $("#results").style.display = "none";
    $("#upload-area").style.display = "block";
}

// ── Classify ────────────────────────────────────────────────────

$("#btn-classify").addEventListener("click", async (e) => {
    e.stopPropagation();
    if (!selectedFile) return;

    $("#upload-area").style.display = "none";
    $("#loading").style.display = "block";
    $("#results").style.display = "none";

    const formData = new FormData();
    formData.append("image", selectedFile);

    try {
        const res = await fetch("/api/classify", { method: "POST", body: formData });
        const data = await res.json();

        if (data.error) {
            alert(data.error);
            $("#loading").style.display = "none";
            $("#upload-area").style.display = "block";
            return;
        }

        renderResults(data);
    } catch (err) {
        alert("Classification failed: " + err.message);
        $("#loading").style.display = "none";
        $("#upload-area").style.display = "block";
    }
});

// ── Render Results ──────────────────────────────────────────────

function renderResults(data) {
    $("#loading").style.display = "none";
    $("#results").style.display = "block";

    const top = data.top_prediction;

    // Top result
    $("#result-img").src = data.image_url;
    $("#result-label").textContent = top.label;
    $("#confidence-fill").style.width = top.score + "%";
    $("#confidence-text").textContent = top.score + "% confidence";
    $("#inference-time").textContent = `Processed in ${data.inference_time}s using ${data.model}`;

    // Bird info
    if (top.family) {
        $("#info-card").style.display = "block";
        $("#info-family").textContent = top.family;
        $("#info-habitat").textContent = top.habitat || "--";
        $("#info-diet").textContent = top.diet || "--";
        if (top.fun_fact) {
            $("#info-fact").textContent = "Fun fact: " + top.fun_fact;
            $("#info-fact").style.display = "block";
        } else {
            $("#info-fact").style.display = "none";
        }
    } else {
        $("#info-card").style.display = "none";
    }

    // All predictions
    const list = $("#predictions-list");
    list.innerHTML = data.predictions.map((p, i) => `
        <div class="pred-row">
            <div class="pred-rank">${i + 1}</div>
            <span class="pred-label">${p.label}</span>
            <div class="pred-bar-wrap">
                <div class="pred-bar" style="width:${p.score}%"></div>
            </div>
            <span class="pred-score">${p.score}%</span>
        </div>
    `).join("");
}

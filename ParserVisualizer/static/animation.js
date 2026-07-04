/* static/animation.js */

let parseSteps = [];
let currentStepIndex = 0;
let isPlaying = false;
let playInterval = null;
let animationDelay = 1250; // default delay in ms
let originalInputTokens = [];

function loadParserSteps(steps, tokens) {
    parseSteps = steps;
    originalInputTokens = tokens;
    currentStepIndex = 0;

    // Stop any running playback
    stopAutotrace();

    // Enable/disable playback buttons
    const controlsExist = document.getElementById("btn-playback-next") !== null;
    if (controlsExist) {
        document.getElementById("btn-playback-next").disabled = (steps.length <= 1);
        document.getElementById("btn-playback-prev").disabled = true;
    }

    // Perform initial display
    if (steps.length > 0) {
        renderStep(0);
    } else {
        clearSimulatorDOM();
    }
}

function renderStep(idx) {
    if (idx < 0 || idx >= parseSteps.length) return;
    currentStepIndex = idx;

    const step = parseSteps[idx];

    // Update step numbers indicator
    const indicator = document.getElementById("parser-step-indicator");
    if (indicator) {
        indicator.textContent = `Step: ${idx + 1} / ${parseSteps.length}`;
    }

    // Update Action Banner elements
    const banner = document.getElementById("parser-action-banner");
    const desc = document.getElementById("parser-action-description");
    if (banner && desc) {
        desc.textContent = step.action;

        // Style banner based on state
        banner.className = "action-banner"; // reset
        if (step.status === 'success') {
            banner.classList.add("success");
            desc.innerHTML = `<span class="text-white font-bold"><i class="bi bi-check-circle-fill"></i> ${step.action}</span>`;
        } else if (step.status === 'error') {
            banner.classList.add("error");
            desc.innerHTML = `<span class="text-white font-bold"><i class="bi bi-exclamation-triangle-fill"></i> ${step.action}</span>`;
        } else {
            desc.textContent = step.action;
        }
    }

    // Render Stack
    const stackContainer = document.getElementById("parser-stack-element");
    if (stackContainer) {
        stackContainer.innerHTML = '';
        // step.stack lists symbols bottom-to-top. Top is index stack.length - 1
        for (let i = 0; i < step.stack.length; i++) {
            const sym = step.stack[i];
            const div = document.createElement("div");
            div.className = "stack-element";
            div.textContent = sym;

            // Highlight top item
            if (i === step.stack.length - 1) {
                div.classList.add("top-item");
            }
            if (sym === 'ε') {
                div.classList.add("epsilon-item");
            }

            stackContainer.appendChild(div);
        }
    }

    // Render Input Tokens Pointer
    const pointerStrip = document.getElementById("input-pointer-strip");
    if (pointerStrip && originalInputTokens) {
        pointerStrip.innerHTML = '';

        // Add $ at end representing EOF
        const displayTokens = [...originalInputTokens, '$'];

        displayTokens.forEach((tok, tIdx) => {
            const div = document.createElement("div");
            div.className = "input-token";
            div.textContent = tok;

            // Active current pointer token
            if (tIdx === step.pointer_idx) {
                div.classList.add("active-token");
            } else if (tIdx < step.pointer_idx) {
                div.classList.add("matched-token");
            }

            pointerStrip.appendChild(div);
        });
    }

    // Highlight Parsing Table Cell
    clearTableHighlights();
    // If step has production applied (e.g. "Apply production E -> T E'") or lookup
    if (step.production && step.remaining_input.length > 0) {
        // Production string looks like: "E -> T E'"
        const part = step.production.split("->");
        if (part.length === 2) {
            const lhs = part[0].trim();
            const lookahead = step.remaining_input[0];

            // We highlight the matching cell in the DOM
            highlightTableCell(lhs, lookahead, step.status === 'error');
        }
    } else if (step.status === 'error' && step.active_node_id !== -1) {
        // If there's an error lookup, we highlight the cell of the top stack symbol and remaining input
        const stackTop = step.stack[step.stack.length - 1]; // X
        const lookahead = step.remaining_input[0]; // a
        if (stackTop && lookahead) {
            highlightTableCell(stackTop, lookahead, true);
        }
    }

    // Update Parse Tree Canvas elements
    updateParseTreeStep(idx, step.active_node_id);

    // Highlight flowchart node
    highlightFlowchartStep(step.action, step.status);

    // Highlight PDA state
    highlightPDAState(step.status);

    // Show/hide suggestions box if error occurs
    const suggestionsPanel = document.getElementById("parser-suggestions-panel");
    const suggestionsList = document.getElementById("parser-suggestions-list");
    if (suggestionsPanel && suggestionsList) {
        if (step.status === 'error' && step.suggestions) {
            suggestionsList.innerHTML = '';
            step.suggestions.forEach(sug => {
                const li = document.createElement("li");
                li.textContent = sug;
                suggestionsList.appendChild(li);
            });
            suggestionsPanel.style.display = "block";
        } else {
            suggestionsPanel.style.display = "none";
        }
    }

    // Update button states
    const btnNext = document.getElementById("btn-playback-next");
    const btnPrev = document.getElementById("btn-playback-prev");
    if (btnNext && btnPrev) {
        btnNext.disabled = (idx === parseSteps.length - 1);
        btnPrev.disabled = (idx === 0);
    }
}

function clearTableHighlights() {
    document.querySelectorAll(".parsing-table td").forEach(cell => {
        cell.classList.remove("highlight-cell");
        cell.classList.remove("conflict-cell");
    });
}

function highlightTableCell(lhs, lookahead, isError) {
    // Escape lookahead string content for safety matching data attributes
    const safeLookahead = lookahead.replace(/"/g, '\\"');
    const cell = document.querySelector(`.parsing-table td[data-lhs="${lhs}"][data-terminal="${safeLookahead}"]`);
    if (cell) {
        if (isError) {
            cell.classList.add("conflict-cell");
        } else {
            cell.classList.add("highlight-cell");
        }

        // Scroll the table cell into view if needed
        cell.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'nearest' });
    }
}

function stepForward() {
    if (currentStepIndex < parseSteps.length - 1) {
        renderStep(currentStepIndex + 1);
    } else {
        stopAutotrace();
    }
}

function stepBackward() {
    if (currentStepIndex > 0) {
        renderStep(currentStepIndex - 1);
    }
}

function toggleAutotrace() {
    const playIcon = document.getElementById("play-icon");
    const playText = document.getElementById("play-text");

    if (isPlaying) {
        stopAutotrace();
    } else {
        if (currentStepIndex === parseSteps.length - 1) {
            currentStepIndex = 0; // restart
        }
        isPlaying = true;
        if (playIcon) playIcon.className = "bi bi-pause-fill";
        if (playText) playText.textContent = "Pause Autotrace";

        playInterval = setInterval(stepForward, animationDelay);
    }
}

function stopAutotrace() {
    isPlaying = false;
    if (playInterval) {
        clearInterval(playInterval);
        playInterval = null;
    }
    const playIcon = document.getElementById("play-icon");
    const playText = document.getElementById("play-text");
    if (playIcon) playIcon.className = "bi bi-play-fill";
    if (playText) playText.textContent = "Play Autotrace";
}

function resetSimulator() {
    stopAutotrace();
    if (parseSteps.length > 0) {
        renderStep(0);
    }
}

function clearSimulatorDOM() {
    stopAutotrace();
    document.getElementById("parser-step-indicator").textContent = "Step: 0 / 0";
    document.getElementById("parser-action-description").textContent = "No active parsing session. Run string simulation.";
    document.getElementById("parser-stack-element").innerHTML = '<div class="text-muted text-center py-5">Empty</div>';
    document.getElementById("input-pointer-strip").innerHTML = '<div class="input-token text-muted">No parsed input.</div>';
    document.getElementById("parser-suggestions-panel").style.display = "none";
    clearTableHighlights();
}

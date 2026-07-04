/* static/script.js */

// Global App State Cache
let activeGrammarCache = "";
let analysisData = null;
let currentStringParseData = null;
let samples = {};

// Cached vis-network structures
let activeHubGraphType = "grammar"; // "grammar", "first_follow", "flowchart", "state_diagram"

document.addEventListener("DOMContentLoaded", () => {
    initNavigation();
    loadSamples();
    setupPlaybackControls();
    setupExportTriggers();
    setupDiagramHubTabs();

    // Setup analyze button action
    document.getElementById("btn-run-pipeline").addEventListener("click", () => {
        runFullPipeline();
    });

    // Automatically trigger arithmetic sample on load to make it run immediately
    setTimeout(() => {
        loadArithmeticDefault();
    }, 400);
});

/* Navigation & Header Updates */
function initNavigation() {
    const navItems = document.querySelectorAll(".sidebar .nav-item");
    const panels = document.querySelectorAll(".app-panel");

    const titleMap = {
        'panel-grammar': { t: 'Grammar Input Console', s: 'Input custom grammar rules or select from preconfigured library samples.' },
        'panel-cleaning': { t: 'Grammar Transformations', s: 'View immediate left recursion elimination and common prefix factoring pipelines.' },
        'panel-firstfollow': { t: 'FIRST and FOLLOW Sets', s: 'Examine generated terminal expansion sets and FIRST/FOLLOW dependency maps.' },
        'panel-table': { t: 'Predictive LL(1) Parsing Table', s: 'Browse generated parsing cells and review conflicts in non-LL(1) grammars.' },
        'panel-parser': { t: 'LL(1) Simulation Lab', s: 'Control step-by-step token matches, parser stack, tape pointer, and parse tree animation.' },
        'panel-diagrams': { t: 'Interconnected Diagram Workspace', s: 'Toggle dependency networks, parsing flowcharts, state loops, and derivations.' }
    };

    navItems.forEach(item => {
        item.addEventListener("click", (e) => {
            e.preventDefault();
            const target = item.getAttribute("data-target");

            navItems.forEach(i => i.classList.remove("active"));
            item.classList.add("active");

            panels.forEach(p => p.classList.remove("active"));
            document.getElementById(target).classList.add("active");

            // Update titles
            const meta = titleMap[target];
            if (meta) {
                document.getElementById("current-title").textContent = meta.t;
                document.getElementById("current-subtitle").textContent = meta.s;
            }

            // Redraw charts if we switched tabs to diagrams or tree to ensure correct dimensions
            if (target === 'panel-diagrams') {
                triggerGraphDraw(activeHubGraphType);
            } else if (target === 'panel-parser' && treeNetwork) {
                treeNetwork.fit();
            }
        });
    });
}

/* Loader helper */
function setLoader(show, text = "") {
    const loader = document.getElementById("loader");
    const label = document.getElementById("loader-text");
    if (loader) {
        loader.style.display = show ? "flex" : "none";
    }
    if (label && text) {
        label.textContent = text;
    }
}

/* Call API samples list */
async function loadSamples() {
    try {
        const res = await fetch('/api/samples');
        samples = await res.json();

        const container = document.getElementById("modal-samples-list");
        container.innerHTML = ''; // clear loading

        Object.keys(samples).forEach(key => {
            const item = samples[key];
            const btn = document.createElement("button");
            btn.className = "list-group-item list-group-item-action text-white mb-2 py-3 px-4 border rounded";
            btn.style.background = "rgba(255, 255, 255, 0.02)";
            btn.style.borderColor = "rgba(255, 255, 255, 0.08)";
            btn.innerHTML = `
                <div class="d-flex justify-content-between align-items-center mb-1">
                    <strong class="text-pink font-bold">${item.name}</strong>
                    <span class="badge" style="background: rgba(223, 182, 255, 0.2); color: var(--purple-pastel); font-family: monospace;">${key}</span>
                </div>
                <div class="row">
                    <div class="col-8 text-mutated small font-mono pre-wrap">${item.grammar}</div>
                    <div class="col-4 text-end text-cyan font-mono small">Default: "${item.default_input}"</div>
                </div>
            `;
            btn.addEventListener("click", () => {
                document.getElementById("grammar-editor").value = item.grammar;
                document.getElementById("input-string-editor").value = item.default_input;

                // Hide modal
                const modalEl = document.getElementById('samplesModal');
                const modal = bootstrap.Modal.getInstance(modalEl);
                if (modal) modal.hide();

                // Fire pipeline
                runFullPipeline();
            });
            container.appendChild(btn);
        });
    } catch (e) {
        console.error("Failed to load grammar repository: ", e);
    }
}

function loadArithmeticDefault() {
    if (samples['arithmetic']) {
        document.getElementById("grammar-editor").value = samples['arithmetic'].grammar;
        document.getElementById("input-string-editor").value = samples['arithmetic'].default_input;
        runFullPipeline();
    }
}

/* Run analysis & parsing engine */
async function runFullPipeline() {
    const grammar = document.getElementById("grammar-editor").value;
    const inputString = document.getElementById("input-string-editor").value;

    if (!grammar.trim()) {
        alert("Please write grammar rules first.");
        return;
    }

    activeGrammarCache = grammar;
    setLoader(true, "Compiling & Analyzing LL(1) Grammar...");

    try {
        // 1. Run grammar pipeline
        const analyzeRes = await fetch('/api/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ grammar: grammar })
        });

        if (!analyzeRes.ok) {
            const err = await analyzeRes.json();
            throw new Error(err.error || "Analysis API failed");
        }

        analysisData = await analyzeRes.json();

        // Populate stats dashboard metrics
        updateMetrics(analysisData.stats);

        // Update summary overview
        updateOverview(analysisData);

        // Update recursion & factoring tabs
        updateTransformationsTab(analysisData);

        // Render FIRST/FOLLOW Sets
        renderFirstFollowSets(analysisData.first.first_sets, analysisData.follow.follow_sets);

        // Build parsing table grid in DOM
        renderParsingTable(analysisData.factored, analysisData.table);

        // Draw grammar dependency graph in secondary tab
        activeHubGraphType = "grammar";
        triggerGraphDraw("grammar");

        // 2. Perform string parsing simulation
        setLoader(true, "Simulating String Parsing steps...");

        const parseRes = await fetch('/api/parse', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                grammar: grammar,
                input_string: inputString
            })
        });

        if (!parseRes.ok) {
            const err = await parseRes.json();
            throw new Error(err.error || "Parsing API failed");
        }

        currentStringParseData = await parseRes.json();

        // Update stack/tape pointer loading
        loadParserSteps(currentStringParseData.steps, currentStringParseData.tokens);

        // Update derivation listings
        renderDerivations(currentStringParseData.leftmost_derivation, currentStringParseData.rightmost_derivation);

        // Load tree
        if (currentStringParseData.parse_tree) {
            initParseTreeNetwork("tree-canvas", currentStringParseData.parse_tree);
        }

        // Set final parse metrics
        updateMetrics(currentStringParseData.stats);

        setLoader(false);

        // Automatically route user to Simulation tab if parsable
        document.querySelector('[data-target="panel-parser"]').click();

    } catch (err) {
        setLoader(false);
        alert("Pipeline Configuration Fault: " + err.message);
    }
}

/* UI updater stats */
function updateMetrics(stats) {
    if (!stats) return;
    document.getElementById("metric-rules").textContent = stats.num_rules || '-';
    document.getElementById("metric-nts").textContent = stats.num_non_terminals || '-';
    document.getElementById("metric-terms").textContent = stats.num_terminals || '-';
    document.getElementById("metric-time").textContent = `${stats.exec_time_ms.toFixed(3)} ms`;
    document.getElementById("metric-mem").textContent = stats.memory_usage || '-';
}

/* UI overview cards */
function updateOverview(data) {
    document.getElementById("card-grammar-summary").style.display = "block";
    document.getElementById("summary-terminals").textContent = data.factored.terminals.join(", ");
    document.getElementById("summary-nonterminals").textContent = data.factored.non_terminals.join(", ");
    document.getElementById("summary-start").textContent = data.factored.start_symbol;

    const ll1Val = document.getElementById("summary-ll1");
    if (data.table.is_ll1) {
        ll1Val.textContent = "Yes (Grammar is LL(1))";
        ll1Val.style.color = "var(--cyan-pastel)";
    } else {
        const ct = data.table.conflicts.length;
        ll1Val.textContent = `No (${ct} parsing conflicts detected)`;
        ll1Val.style.color = "var(--neon-danger)";
    }
}

/* Transformations */
function updateTransformationsTab(data) {
    // Left Recursion Original and Cleaned
    document.getElementById("lr-original-grammar").textContent = formatRulesText(data.original.rules);
    document.getElementById("lr-cleaned-grammar").textContent = formatRulesText(data.left_recursion.rules);

    // Left Recursion Logs
    const lrContainer = document.getElementById("lr-steps-container");
    lrContainer.innerHTML = '';
    if (data.left_recursion.steps.length === 0) {
        lrContainer.innerHTML = '<p class="text-muted italic">Elegent! No Left Recursion was located in rules.</p>';
    } else {
        data.left_recursion.steps.forEach(step => {
            const div = document.createElement("div");
            div.className = "step-card";
            div.innerHTML = `
                <div class="step-card-header">${step.description}</div>
                <div class="step-card-body">
                    <div class="rule-replacement"><span class="removed-rules">${step.removed.join(' | ')}</span> <i class="bi bi-arrow-right"></i> <span class="added-rules">${step.added.join(' | ')}</span></div>
                </div>
            `;
            lrContainer.appendChild(div);
        });
    }

    // Left Factoring
    document.getElementById("lf-original-grammar").textContent = formatRulesText(data.left_recursion.rules);
    document.getElementById("lf-cleaned-grammar").textContent = formatRulesText(data.factored.rules);

    // Factoring Logs
    const lfContainer = document.getElementById("lf-steps-container");
    lfContainer.innerHTML = '';
    if (data.factored.steps.length === 0) {
        lfContainer.innerHTML = '<p class="text-muted italic">Great! No common prefixes requiring factoring were located.</p>';
    } else {
        data.factored.steps.forEach(step => {
            const div = document.createElement("div");
            div.className = "step-card";
            div.innerHTML = `
                <div class="step-card-header">${step.description}</div>
                <div class="step-card-body">
                    <div class="rule-replacement"><span class="removed-rules">${step.removed.join(' | ')}</span> <i class="bi bi-arrow-right"></i> <span class="added-rules">${step.added.join(' | ')}</span></div>
                </div>
            `;
            lfContainer.appendChild(div);
        });
    }
}

function formatRulesText(rules) {
    // Groups rules by LHS
    const grouped = {};
    rules.forEach(r => {
        if (!grouped[r.lhs]) grouped[r.lhs] = [];
        grouped[r.lhs].push(r.rhs.join(" "));
    });
    return Object.keys(grouped).map(lhs => `${lhs} -> ${grouped[lhs].join(" | ")}`).join("\n");
}

/* FIRST & FOLLOW sets formatting */
function renderFirstFollowSets(first, follow) {
    const firstCont = document.getElementById("first-sets-container");
    const followCont = document.getElementById("follow-sets-container");

    firstCont.innerHTML = '';
    followCont.innerHTML = '';

    // Build FIRST
    Object.keys(first).forEach(nt => {
        const div = document.createElement("div");
        div.className = "anim-set-card";
        div.innerHTML = `
            <span class="set-nt">FIRST(${nt})</span>
            <span class="set-values">{ ${first[nt].join(', ')} }</span>
        `;
        firstCont.appendChild(div);
    });

    // Build FOLLOW
    Object.keys(follow).forEach(nt => {
        const div = document.createElement("div");
        div.className = "anim-set-card";
        div.innerHTML = `
            <span class="set-nt">FOLLOW(${nt})</span>
            <span class="set-values">{ ${follow[nt].join(', ')} }</span>
        `;
        followCont.appendChild(div);
    });
}

/* Generate LL(1) Table grid */
function renderParsingTable(grammar, tableData) {
    const container = document.getElementById("table-ll1-element");
    container.innerHTML = ''; // clear table

    const terminals = [...grammar.terminals, '$'];
    const nonTerminals = grammar.non_terminals;

    // Build Header
    const thead = document.createElement("thead");
    const rHead = document.createElement("tr");

    const thnt = document.createElement("th");
    thnt.textContent = "Non-Terminal";
    rHead.appendChild(thnt);

    terminals.forEach(t => {
        const tht = document.createElement("th");
        tht.textContent = t;
        rHead.appendChild(tht);
    });
    thead.appendChild(rHead);
    container.appendChild(thead);

    // Build Body
    const tbody = document.createElement("tbody");
    nonTerminals.forEach(nt => {
        const row = document.createElement("tr");

        const tdHeader = document.createElement("td");
        tdHeader.className = "row-header";
        tdHeader.textContent = nt;
        row.appendChild(tdHeader);

        terminals.forEach(t => {
            const td = document.createElement("td");
            // Set metadata attributes for animation tracing
            td.setAttribute("data-lhs", nt);
            td.setAttribute("data-terminal", t);

            const cellRules = tableData.table[nt][t] || [];

            if (cellRules.length === 0) {
                td.innerHTML = `<span class="text-secondary">-</span>`;
            } else {
                // If conflict, wrap cell in border warnings
                if (cellRules.length > 1) {
                    td.classList.add("conflict-border");
                    // Show all rules inside cell
                    let innerHTML = '';
                    cellRules.forEach(idx => {
                        const rule = grammar.rules[idx];
                        innerHTML += `<div class="table-cell-prod mb-1">${rule.lhs} ➔ ${rule.rhs.join(" ")}</div>`;
                    });
                    innerHTML += `<div class="conflict-warning"><i class="bi bi-exclamation-triangle-fill"></i> Conflict</div>`;
                    td.innerHTML = innerHTML;
                } else {
                    const rule = grammar.rules[cellRules[0]];
                    td.innerHTML = `<div class="table-cell-prod">${rule.lhs} ➔ ${rule.rhs.join(" ")}</div>`;
                }
            }
            row.appendChild(td);
        });

        tbody.appendChild(row);
    });
    container.appendChild(tbody);
}

/* Derivations Sequence */
function renderDerivations(leftmost, rightmost) {
    const lmCont = document.getElementById("leftmost-derivation-list");
    const rmCont = document.getElementById("rightmost-derivation-list");

    lmCont.innerHTML = '';
    rmCont.innerHTML = '';

    if (!leftmost || leftmost.length === 0) {
        lmCont.innerHTML = '<p class="text-muted italic">Simulation incomplete.</p>';
        rmCont.innerHTML = '<p class="text-muted italic">Simulation incomplete.</p>';
        return;
    }

    leftmost.forEach((step, idx) => {
        const div = document.createElement("div");
        div.className = "deriv-step";
        div.innerHTML = `<span>➔ Step ${idx}:</span> ${step}`;
        lmCont.appendChild(div);
    });

    rightmost.forEach((step, idx) => {
        const div = document.createElement("div");
        div.className = "deriv-step";
        div.innerHTML = `<span>➔ Step ${idx}:</span> ${step}`;
        rmCont.appendChild(div);
    });
}

/* Playback Lab Deck listeners */
function setupPlaybackControls() {
    document.getElementById("btn-playback-next").addEventListener("click", stepForward);
    document.getElementById("btn-playback-prev").addEventListener("click", stepBackward);
    document.getElementById("btn-playback-play").addEventListener("click", toggleAutotrace);
    document.getElementById("btn-playback-restart").addEventListener("click", resetSimulator);

    const slider = document.getElementById("slider-playback-speed");
    const speedLbl = document.getElementById("playback-speed-lbl");
    slider.addEventListener("input", (e) => {
        animationDelay = Number(e.target.value);
        speedLbl.textContent = animationDelay;

        // Reset timer interval if playing is active
        if (isPlaying) {
            stopAutotrace();
            toggleAutotrace();
        }
    });
}

/* Exports Panel dispatcher */
function setupExportTriggers() {
    // JPG/PNG Parse Tree Action
    document.getElementById("btn-export-tree-png").addEventListener("click", () => {
        exportTreePNG();
    });

    // Grammar configuration exports
    document.getElementById("btn-export-grammar-json").addEventListener("click", () => {
        if (!analysisData) {
            alert("Analyze grammar first.");
            return;
        }
        const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(analysisData, null, 2));
        const link = document.createElement('a');
        link.setAttribute("href", dataStr);
        link.setAttribute("download", "grammar_analysis.json");
        link.click();
    });

    // First/Follow Card export html2pdf
    document.getElementById("btn-export-first-follow-pdf").addEventListener("click", () => {
        if (!analysisData) {
            alert("No computed sets to export.");
            return;
        }
        const target = document.getElementById("pdf-export-area");
        // Transiently show PDF title description
        const pdfOnly = target.querySelector(".pdf-only");
        if (pdfOnly) pdfOnly.classList.remove("d-none");

        const opt = {
            margin: 1,
            filename: 'first_follow_sets.pdf',
            image: { type: 'jpeg', quality: 0.98 },
            html2canvas: { scale: 2, backgroundColor: '#0d0a1a' },
            jsPDF: { unit: 'in', format: 'letter', orientation: 'portrait' }
        };

        html2pdf().from(target).set(opt).save().then(() => {
            if (pdfOnly) pdfOnly.classList.add("d-none");
        });
    });

    // Parsing Table Grid -> CSV formatter
    document.getElementById("btn-export-table-csv").addEventListener("click", () => {
        if (!analysisData) {
            alert("No parsing table built yet.");
            return;
        }

        const terminals = [...analysisData.factored.terminals, '$'];
        let csvContent = "data:text/csv;charset=utf-8,";

        // Build header line
        csvContent += "Non-Terminal," + terminals.join(",") + "\n";

        analysisData.factored.non_terminals.forEach(nt => {
            let row = nt;
            terminals.forEach(t => {
                const cellRules = analysisData.table.table[nt][t] || [];
                if (cellRules.length === 0) {
                    row += ",-";
                } else {
                    const ruleForms = cellRules.map(idx => {
                        const r = analysisData.factored.rules[idx];
                        return `${r.lhs}->${r.rhs.join(" ")}`;
                    });
                    // Quote to prevent comma break within string rules
                    row += `,"${ruleForms.join(" | ")}"`;
                }
            });
            csvContent += row + "\n";
        });

        const link = document.createElement("a");
        link.setAttribute("href", encodeURI(csvContent));
        link.setAttribute("download", "ll1_parsing_table.csv");
        link.click();
    });
}

/* Secondary Diagram Canvas Workspace switcher */
function setupDiagramHubTabs() {
    const btnDep = document.getElementById("btn-diagram-dep");
    const btnFf = document.getElementById("btn-diagram-ff");
    const btnFlow = document.getElementById("btn-diagram-flow");
    const btnState = document.getElementById("btn-diagram-state");
    const btnDeriv = document.getElementById("btn-diagram-deriv");

    const btns = [btnDep, btnFf, btnFlow, btnState, btnDeriv];

    const mapType = {
        'btn-diagram-dep': 'grammar',
        'btn-diagram-ff': 'first_follow',
        'btn-diagram-flow': 'flowchart',
        'btn-diagram-state': 'state_diagram',
        'btn-diagram-deriv': 'derivations'
    };

    btns.forEach(btn => {
        btn.addEventListener("click", () => {
            btns.forEach(b => b.classList.remove("active"));
            btn.classList.add("active");

            const graphType = mapType[btn.id];
            activeHubGraphType = graphType;

            // Toggle visibility of derivation sequences panels vs networking canvas
            const canvasSlot = document.getElementById("hub-graph-canvas");
            const derivSlot = document.getElementById("hub-deriv-text-panel");

            if (graphType === 'derivations') {
                canvasSlot.style.display = "none";
                derivSlot.style.display = "block";
            } else {
                canvasSlot.style.display = "block";
                derivSlot.style.display = "none";
                triggerGraphDraw(graphType);
            }
        });
    });
}

function triggerGraphDraw(type) {
    if (!analysisData) return;

    const rawG = analysisData.graphs[type];
    if (rawG) {
        drawHubGraph("hub-graph-canvas", rawG, type);
    }
}

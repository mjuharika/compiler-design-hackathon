/* static/tree.js */

let treeNetwork = null;
let treeNodesDataSet = null;
let treeEdgesDataSet = null;
let originalTreeRaw = null; // keeps track of all nodes/edges from backend

// Tracks collapsed nodes (hidden children)
let collapsedNodeIds = new Set();

function initParseTreeNetwork(containerId, rawTreeData) {
    originalTreeRaw = rawTreeData;
    collapsedNodeIds.clear();
    
    const container = document.getElementById(containerId);
    if (!container) return;
    
    // Convert to vis-network format
    const nodes = [];
    const edges = [];
    
    // Initially we don't display anything until step animation starts,
    // or we display the full tree. Let's initialize with empty DataSets.
    treeNodesDataSet = new vis.DataSet(nodes);
    treeEdgesDataSet = new vis.DataSet(edges);
    
    const data = {
        nodes: treeNodesDataSet,
        edges: treeEdgesDataSet
    };
    
    const options = {
        layout: {
            hierarchical: {
                direction: 'UD', // Up-Down
                sortMethod: 'directed',
                nodeSpacing: 120,
                levelSeparation: 80,
                parentCentralization: true
            }
        },
        physics: {
            enabled: false // hierarchical static placement
        },
        nodes: {
            font: {
                face: 'Outfit',
                size: 14,
                color: '#f2eefa'
            },
            shape: 'box',
            borderWidth: 2,
            margin: { top: 8, bottom: 8, left: 15, right: 15 },
            shadow: {
                enabled: true,
                color: 'rgba(0,0,0,0.3)',
                size: 6,
                x: 2,
                y: 2
            }
        },
        edges: {
            color: {
                color: 'var(--glass-border)',
                highlight: '#dfb6ff',
                hover: '#ffacc7'
            },
            width: 1.5,
            arrows: {
                to: { enabled: false }
            },
            smooth: {
                type: 'cubicBezier',
                forceDirection: 'vertical',
                roundness: 0.5
            }
        },
        interaction: {
            dragNodes: true,
            zoomView: true,
            dragView: true,
            hover: true
        }
    };
    
    treeNetwork = new vis.Network(container, data, options);
    
    // Add double-click toggle for expand/collapse
    treeNetwork.on("doubleClick", function (params) {
        if (params.nodes.length > 0) {
            const nodeId = params.nodes[0];
            toggleNodeCollapse(nodeId);
        }
    });
}

function updateParseTreeStep(stepIdx, activeNodeId) {
    if (!originalTreeRaw || !treeNodesDataSet || !treeEdgesDataSet) return;
    
    const visibleNodes = [];
    const visibleEdges = [];
    
    // A helper to determine if a node's parent is collapsed
    const isParentCollapsed = (nodeId) => {
        let node = originalTreeRaw.nodes.find(n => n.id === nodeId);
        while (node && node.parent_id !== null) {
            if (collapsedNodeIds.has(node.parent_id)) {
                return true;
            }
            node = originalTreeRaw.nodes.find(n => n.id === node.parent_id);
        }
        return false;
    };
    
    // Filter nodes active at or before stepIdx, excluding children of collapsed parents
    originalTreeRaw.nodes.forEach(node => {
        if (node.step_created <= stepIdx) {
            let isParentHidden = isParentCollapsed(node.id);
            if (!isParentHidden) {
                // Style node based on type and match state
                let color = {
                    background: 'rgba(46, 28, 74, 0.6)',
                    border: 'rgba(255, 255, 255, 0.1)'
                };
                let borderDashes = false;
                
                // Color node classes
                if (node.id === activeNodeId) {
                    color = {
                        background: 'rgba(255, 172, 199, 0.3)',
                        border: '#ffacc7'
                    };
                } else if (node.type === 'error') {
                    color = {
                        background: 'rgba(255, 107, 139, 0.3)',
                        border: '#ff6b8b'
                    };
                } else if (node.type === 'epsilon') {
                    color = {
                        background: 'rgba(255, 255, 255, 0.05)',
                        border: 'rgba(255, 255, 255, 0.15)'
                    };
                    borderDashes = true;
                } else if (node.type === 'root') {
                    color = {
                        background: 'rgba(223, 182, 255, 0.25)',
                        border: '#dfb6ff'
                    };
                } else if (node.type === 'terminal') {
                    // check if matched
                    const isMatched = node.step_processed !== -1 && node.step_processed <= stepIdx;
                    color = {
                        background: isMatched ? 'rgba(178, 247, 239, 0.2)' : 'rgba(255, 255, 255, 0.02)',
                        border: isMatched ? '#b2f7ef' : 'rgba(255, 255, 255, 0.1)'
                    };
                } else {
                    // Non-terminal
                    const isProcessed = node.step_processed !== -1 && node.step_processed <= stepIdx;
                    color = {
                        background: isProcessed ? 'rgba(223, 182, 255, 0.1)' : 'rgba(255, 255, 255, 0.02)',
                        border: isProcessed ? '#dfb6ff' : 'rgba(255, 255, 255, 0.15)'
                    };
                }
                
                // Add Collapsed indicator inside label
                let nodeLabel = node.label;
                if (collapsedNodeIds.has(node.id)) {
                    nodeLabel += " [ + ]";
                }
                
                visibleNodes.push({
                    id: node.id,
                    label: nodeLabel,
                    color: color,
                    shape: node.type === 'epsilon' ? 'ellipse' : 'box',
                    borderWidth: node.id === activeNodeId ? 3 : 1.5,
                    borderWidthSelected: 3,
                    shapeProperties: {
                        borderDashes: borderDashes
                    }
                });
            }
        }
    });
    
    // Filter edges active at or before stepIdx
    originalTreeRaw.edges.forEach(edge => {
        if (edge.step_created <= stepIdx) {
            // Check if both 'from' and 'to' nodes are visible
            const fromVisible = visibleNodes.some(n => n.id === edge.from);
            const toVisible = visibleNodes.some(n => n.id === edge.to);
            
            if (fromVisible && toVisible) {
                visibleEdges.push({
                    id: `${edge.from}-${edge.to}`,
                    from: edge.from,
                    to: edge.to,
                    color: {
                        color: edge.from === activeNodeId || edge.to === activeNodeId ? '#ffacc7' : 'rgba(255, 255, 255, 0.1)'
                    },
                    width: edge.from === activeNodeId || edge.to === activeNodeId ? 2 : 1
                });
            }
        }
    });
    
    // Load into DataSet updates
    treeNodesDataSet.clear();
    treeNodesDataSet.add(visibleNodes);
    
    treeEdgesDataSet.clear();
    treeEdgesDataSet.add(visibleEdges);
}

function toggleNodeCollapse(nodeId) {
    if (!originalTreeRaw) return;
    
    // Check if node has children
    const hasChildren = originalTreeRaw.edges.some(e => e.from === nodeId);
    if (!hasChildren) return; // Leaf node, cannot collapse
    
    if (collapsedNodeIds.has(nodeId)) {
        collapsedNodeIds.delete(nodeId);
    } else {
        collapsedNodeIds.add(nodeId);
    }
    
    // Trigger redraw of current step in animation.js
    if (typeof currentStepIndex !== 'undefined') {
        const activeNodeId = parseSteps[currentStepIndex]?.active_node_id;
        updateParseTreeStep(currentStepIndex, activeNodeId);
    }
}

function exportTreePNG() {
    if (!treeNetwork) {
        alert("Parse Tree network not initialized.");
        return;
    }
    
    // Draw background color first so the file isn't transparent
    const canvas = treeNetwork.canvas.frame.canvas;
    const tempCanvas = document.createElement("canvas");
    tempCanvas.width = canvas.width;
    tempCanvas.height = canvas.height;
    const ctx = tempCanvas.getContext("2d");
    
    // Style backdrop
    ctx.fillStyle = "#110e20";
    ctx.fillRect(0, 0, tempCanvas.width, tempCanvas.height);
    
    // Draw vis network
    ctx.drawImage(canvas, 0, 0);
    
    const dataUrl = tempCanvas.toDataURL("image/png");
    const link = document.createElement("a");
    link.href = dataUrl;
    link.download = `parse_tree_step_${typeof currentStepIndex !== 'undefined' ? currentStepIndex + 1 : 1}.png`;
    link.click();
}

/* static/graph.js */

let hubNetwork = null;
let hubNodesDataSet = null;
let hubEdgesDataSet = null;
let currentGraphType = 'grammar'; // 'grammar', 'first_follow', 'flowchart', 'state_diagram'
let currentRawGraphData = null;

function drawHubGraph(containerId, graphData, graphType) {
    currentGraphType = graphType;
    currentRawGraphData = graphData;

    const container = document.getElementById(containerId);
    if (!container) return;

    // We clone nodes and edges to avoid modifying raw data objects
    const nodes = JSON.parse(JSON.stringify(graphData.nodes));
    const edges = JSON.parse(JSON.stringify(graphData.edges));

    hubNodesDataSet = new vis.DataSet(nodes);
    hubEdgesDataSet = new vis.DataSet(edges);

    const data = {
        nodes: hubNodesDataSet,
        edges: hubEdgesDataSet
    };

    let options = {
        nodes: {
            font: { face: 'Outfit', size: 14, color: '#f2eefa' },
            borderWidth: 2,
            shadow: true
        },
        edges: {
            width: 1.5,
            smooth: {
                enabled: true,
                type: 'continuous'
            }
        },
        interaction: {
            dragNodes: true,
            zoomView: true,
            dragView: true,
            hover: true
        }
    };

    // Apply specific layouts based on graph type
    if (graphType === 'flowchart') {
        options.layout = {
            hierarchical: {
                enabled: false // We use pre-coded manual coordinates for perfect presentation
            }
        };
        options.physics = { enabled: false };

        // Enhance flowchart shapes and borders
        nodes.forEach(n => {
            n.font = { face: 'Outfit', size: 13, color: '#110e20', bold: true };
            if (n.shape === 'diamond') {
                n.color = { background: '#ffd1dc', border: '#ffacc7' };
            } else if (n.shape === 'ellipse') {
                n.color = { background: '#c7ceea', border: '#b28dff' };
            } else {
                n.color = { background: '#dfb6ff', border: '#c6aaff' };
            }
        });

    } else if (graphType === 'state_diagram') {
        options.layout = { enabled: false };
        options.physics = { enabled: false };

        nodes.forEach(n => {
            n.font = { face: 'Outfit', size: 14, color: '#110e20', bold: true };
        });

    } else {
        // 'grammar' or 'first_follow' -> standard force directed
        options.physics = {
            enabled: true,
            solver: 'forceAtlas2Based',
            forceAtlas2Based: {
                gravitationalConstant: -50,
                centralGravity: 0.01,
                springLength: 100,
                springConstant: 0.08
            },
            stabilization: {
                iterations: 150,
                updateInterval: 25
            }
        };

        // Add shape adjustments
        if (graphType === 'first_follow') {
            nodes.forEach(n => {
                n.font = { face: 'Outfit', size: 13, color: '#110e20', bold: true };
            });
        }
    }

    hubNetwork = new vis.Network(container, data, options);
}

/**
 * Highlights a node in the Flowchart graph corresponding to the current step action.
 */
function highlightFlowchartStep(action, status) {
    if (currentGraphType !== 'flowchart' || !hubNodesDataSet) return;

    let targetNodeId = 'f_top'; // default

    if (status === 'success') {
        targetNodeId = 'f_accept';
    } else if (status === 'error') {
        if (action.includes('Mismatched')) {
            targetNodeId = 'f_err_match';
        } else if (action.includes('Illegal') || action.includes('No production')) {
            targetNodeId = 'f_err_syntax';
        } else if (action.includes('Stack is empty')) {
            targetNodeId = 'f_err_eof';
        }
    } else {
        // normal action
        if (action.startsWith('Match')) {
            targetNodeId = 'f_match';
        } else if (action.startsWith('Apply')) {
            targetNodeId = 'f_expand';
        } else if (action.includes('Table')) {
            targetNodeId = 'f_lookup';
        }
    }

    // Reset all nodes to original colors, and draw target node with glowing colors
    const nodesToUpdate = [];
    currentRawGraphData.nodes.forEach(node => {
        let bg = node.color;
        let border = 'rgba(255, 255, 255, 0.2)';
        let fontColor = '#110e20';

        if (node.id === targetNodeId) {
            bg = '#ffacc7';
            border = '#ff6b8b';
            fontColor = '#110e20';
        } else {
            bg = node.color;
            border = 'rgba(255, 255, 255, 0.1)';
            fontColor = '#f2eefa';
        }

        nodesToUpdate.push({
            id: node.id,
            color: { background: bg, border: border },
            font: { color: fontColor, face: 'Outfit', bold: node.id === targetNodeId }
        });
    });

    hubNodesDataSet.update(nodesToUpdate);
}

/**
 * Highlights a node in the PDA State Diagram.
 */
function highlightPDAState(status) {
    if (currentGraphType !== 'state_diagram' || !hubNodesDataSet) return;

    let targetStateId = 's_loop';

    if (status === 'success') {
        targetStateId = 's_accept';
    } else if (status === 'error') {
        targetStateId = 's_error';
    }

    const nodesToUpdate = [];
    currentRawGraphData.nodes.forEach(node => {
        let bg = node.color;
        let border = 'rgba(255, 255, 255, 0.2)';

        if (node.id === targetStateId) {
            bg = node.id === 's_accept' ? '#b2f7ef' : (node.id === 's_error' ? '#ff6b8b' : '#ffacc7');
            border = '#ffffff';
        } else {
            bg = 'rgba(255, 255, 255, 0.05)';
            border = 'rgba(255, 255, 255, 0.15)';
        }

        nodesToUpdate.push({
            id: node.id,
            color: { background: bg, border: border },
            font: { color: node.id === targetStateId ? '#110e20' : '#b0a4c8', face: 'Outfit' }
        });
    });

    hubNodesDataSet.update(nodesToUpdate);
}

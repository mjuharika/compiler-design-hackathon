import networkx as nx

def generate_grammar_dependency_graph(grammar_dict):
    """
    Creates a dependency graph: nodes are Non-terminals,
    directed edges point to targets referenced in productions.
    """
    non_terminals = grammar_dict['non_terminals']
    rules = grammar_dict['rules']
    
    # Use NetworkX to construct and structure nodes
    G = nx.DiGraph()
    for nt in non_terminals:
        G.add_node(nt, label=nt, group='non_terminal')
        
    for rule in rules:
        lhs = rule['lhs']
        rhs = rule['rhs']
        for symbol in rhs:
            if symbol in non_terminals:
                G.add_edge(lhs, symbol)
                
    # Format for vis-network
    nodes = []
    for node, data in G.nodes(data=True):
        nodes.append({
            'id': node,
            'label': node,
            'title': f"Non-terminal: {node}",
            'color': '#ffb7b2' if node == grammar_dict['start_symbol'] else '#e2bbf7'
        })
        
    edges = []
    for u, v in G.edges():
        edges.append({
            'from': u,
            'to': v,
            'arrows': 'to',
            'color': '#b28dff'
        })
        
    return {'nodes': nodes, 'edges': edges}


def generate_first_follow_graph(first_info, follow_info, grammar_dict):
    """
    Builds a FIRST/FOLLOW dependency graph.
    Nodes: FIRST(A) and FOLLOW(A) sets.
    Edges: dependency flow links.
    """
    non_terminals = grammar_dict['non_terminals']
    first_deps = first_info.get('dependencies', [])
    follow_deps = follow_info.get('dependencies', [])
    
    nodes = []
    edges = []
    
    # 1. Add FIRST nodes
    for nt in non_terminals:
        first_items = ", ".join(first_info['first_sets'].get(nt, []))
        nodes.append({
            'id': f"FIRST({nt})",
            'label': f"FIRST({nt})\n{{{first_items}}}",
            'title': f"FIRST set of {nt}: {{{first_items}}}",
            'color': '#ffb7b2',
            'shape': 'box'
        })
        
    # 2. Add FOLLOW nodes
    for nt in non_terminals:
        follow_items = ", ".join(follow_info['follow_sets'].get(nt, []))
        nodes.append({
            'id': f"FOLLOW({nt})",
            'label': f"FOLLOW({nt})\n{{{follow_items}}}",
            'title': f"FOLLOW set of {nt}: {{{follow_items}}}",
            'color': '#bbf2f6',
            'shape': 'box'
        })
        
    # 3. Add Edges from FIRST dependencies
    for dep in first_deps:
        edges.append({
            'from': dep['from'],
            'to': dep['to'],
            'arrows': 'to',
            'label': 'flows to',
            'color': '#ff9aa2',
            'dashes': True
        })
        
    # 4. Add Edges from FOLLOW dependencies
    for dep in follow_deps:
        edges.append({
            'from': dep['from'],
            'to': dep['to'],
            'arrows': 'to',
            'label': 'flows to',
            'color': '#85e3ff',
            'dashes': True
        })
        
    # 5. Cross-dependency: If A -> alpha B beta and epsilon in FIRST(beta),
    # FOLLOW(B) depends on FOLLOW(A), which is already handled in follow_deps.
    # What about FIRST contributing to FOLLOW?
    # If A -> alpha B beta, FIRST(beta) \ {epsilon} flows to FOLLOW(B).
    # We can draw edges from FIRST(beta_nonterminals) to FOLLOW(B) if applicable.
    # Let's add simple visual relations: FIRST(A) contribution is computed from productions.
    # If a rule A -> alpha B beta exists, write edges from FIRST(X) to FOLLOW(B) for X in beta.
    rules = grammar_dict['rules']
    for rule in rules:
        rhs = rule['rhs']
        for i, symbol in enumerate(rhs):
            if symbol in non_terminals:
                # Look at elements after symbol
                rest = rhs[i+1:]
                for r_sym in rest:
                    if r_sym in non_terminals:
                        # FIRST(r_sym) contributes to FOLLOW(symbol)
                        edge = {
                            'from': f"FIRST({r_sym})",
                            'to': f"FOLLOW({symbol})",
                            'arrows': 'to',
                            'label': 'contributes to',
                            'color': '#c7ceea',
                            'dashes': False
                        }
                        if edge not in edges:
                            edges.append(edge)
                    break # Only first non-terminal in rest contributes directly unless matches epsilon
                    
    return {'nodes': nodes, 'edges': edges}


def generate_parser_flowchart():
    """
    Generates a list of nodes and edges of the LL(1) parser flowchart.
    Useful for highlighting execution path step-by-step.
    """
    nodes = [
        {'id': 'f_start', 'label': 'START', 'color': '#c7ceea', 'shape': 'ellipse', 'x': 0, 'y': 0},
        {'id': 'f_init', 'label': 'Push $ and Start Symbol S\nSet pointer to 0', 'color': '#e2bbf7', 'shape': 'box', 'x': 0, 'y': 100},
        {'id': 'f_top', 'label': 'Pop stack top (X)\nRead lookahead token (a)', 'color': '#e2bbf7', 'shape': 'box', 'x': 0, 'y': 220},
        {'id': 'f_check_eof', 'label': 'Is X == $?', 'color': '#ffb7b2', 'shape': 'diamond', 'x': 0, 'y': 340},
        {'id': 'f_accept_cond', 'label': 'Is a == $?', 'color': '#ffb7b2', 'shape': 'diamond', 'x': -150, 'y': 440},
        {'id': 'f_accept', 'label': 'ACCEPT\n(Parsed Successfully!)', 'color': '#b2f7ef', 'shape': 'ellipse', 'x': -250, 'y': 560},
        {'id': 'f_err_eof', 'label': 'ERROR\n(Extra Input)', 'color': '#ffb7b2', 'shape': 'box', 'x': -50, 'y': 560},
        {'id': 'f_check_term', 'label': 'Is X a Terminal?', 'color': '#ffd1dc', 'shape': 'diamond', 'x': 200, 'y': 340},
        {'id': 'f_match_cond', 'label': 'Does X == a?', 'color': '#ffd1dc', 'shape': 'diamond', 'x': 150, 'y': 460},
        {'id': 'f_match', 'label': 'MATCH\n(Advance Input Pointer)', 'color': '#b2f7ef', 'shape': 'box', 'x': 50, 'y': 580},
        {'id': 'f_err_match', 'label': 'ERROR\n(Mismatched Terminal)', 'color': '#ffb7b2', 'shape': 'box', 'x': 250, 'y': 580},
        {'id': 'f_lookup', 'label': 'Lookup Table[X][a]', 'color': '#dfccfb', 'shape': 'box', 'x': 380, 'y': 420},
        {'id': 'f_lookup_cond', 'label': 'Is Table[X][a]\nfilled?', 'color': '#dfccfb', 'shape': 'diamond', 'x': 380, 'y': 520},
        {'id': 'f_expand', 'label': 'EXPAND\n(Push RHS of rule\nin reverse order)', 'color': '#b2f7ef', 'shape': 'box', 'x': 380, 'y': 660},
        {'id': 'f_err_syntax', 'label': 'ERROR\n(Syntax/Blank Table)', 'color': '#ffb7b2', 'shape': 'box', 'x': 550, 'y': 620}
    ]
    
    edges = [
        {'from': 'f_start', 'to': 'f_init', 'arrows': 'to'},
        {'from': 'f_init', 'to': 'f_top', 'arrows': 'to'},
        {'from': 'f_top', 'to': 'f_check_eof', 'arrows': 'to'},
        
        # EOF check paths
        {'from': 'f_check_eof', 'to': 'f_accept_cond', 'arrows': 'to', 'label': 'Yes'},
        {'from': 'f_check_eof', 'to': 'f_check_term', 'arrows': 'to', 'label': 'No'},
        
        # Accept condition paths
        {'from': 'f_accept_cond', 'to': 'f_accept', 'arrows': 'to', 'label': 'Yes'},
        {'from': 'f_accept_cond', 'to': 'f_err_eof', 'arrows': 'to', 'label': 'No'},
        
        # Terminal check paths
        {'from': 'f_check_term', 'to': 'f_match_cond', 'arrows': 'to', 'label': 'Yes'},
        {'from': 'f_check_term', 'to': 'f_lookup', 'arrows': 'to', 'label': 'No'},
        
        # Match condition paths
        {'from': 'f_match_cond', 'to': 'f_match', 'arrows': 'to', 'label': 'Yes'},
        {'from': 'f_match_cond', 'to': 'f_err_match', 'arrows': 'to', 'label': 'No'},
        
        # Table lookup paths
        {'from': 'f_lookup', 'to': 'f_lookup_cond', 'arrows': 'to'},
        {'from': 'f_lookup_cond', 'to': 'f_expand', 'arrows': 'to', 'label': 'Yes'},
        {'from': 'f_lookup_cond', 'to': 'f_err_syntax', 'arrows': 'to', 'label': 'No'},
        
        # Loops back to top
        {'from': 'f_match', 'to': 'f_top', 'arrows': 'to', 'color': '#a0e7e5', 'smooth': {'type': 'curvedCW', 'roundness': 0.4}},
        {'from': 'f_expand', 'to': 'f_top', 'arrows': 'to', 'color': '#a0e7e5', 'smooth': {'type': 'curvedCCW', 'roundness': 0.4}}
    ]
    
    return {'nodes': nodes, 'edges': edges}


def generate_pda_state_diagram():
    """
    Generates parser state diagram (representation of the PDA).
    """
    nodes = [
        {'id': 's_start', 'label': 'Start', 'shape': 'circle', 'color': '#c7ceea', 'x': -200, 'y': 0},
        {'id': 's_loop', 'label': 'Parsing\n(Loop)', 'shape': 'doublecircle', 'color': '#ffb7b2', 'title': 'Stack operations occurring here', 'x': 0, 'y': 0},
        {'id': 's_accept', 'label': 'Accept\n(Success)', 'shape': 'circle', 'color': '#b2f7ef', 'title': 'Input parsed successfully', 'x': 200, 'y': -80},
        {'id': 's_error', 'label': 'Error\n(Halt)', 'shape': 'circle', 'color': '#ffccd5', 'title': 'Syntax error or mismatch reached', 'x': 200, 'y': 80}
    ]
    
    edges = [
        {'from': 's_start', 'to': 's_loop', 'arrows': 'to', 'label': 'initialize stack\n[$, S]'},
        {'from': 's_loop', 'to': 's_loop', 'arrows': 'to', 'label': 'Match terminal (pop / advance)\nExpand NT (pop NT / push RHS)', 'smooth': {'type': 'loop', 'aspectRatio': 1.0}},
        {'from': 's_loop', 'to': 's_accept', 'arrows': 'to', 'label': 'Stack [$, $]\nEOF reached'},
        {'from': 's_loop', 'to': 's_error', 'arrows': 'to', 'label': 'Mismatch\nor blank cell'}
    ]
    
    return {'nodes': nodes, 'edges': edges}

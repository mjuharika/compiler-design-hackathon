import re
from parse_tree import ParseTree

def tokenize_input(input_str, terminals):
    """
    Tokenizes input string. If spaces are present, splits by spaces.
    Otherwise, tokenizes matching terminals (longest prefix match).
    """
    input_str = input_str.strip()
    if not input_str:
        return []
        
    # Split by spaces if spacing is present
    if ' ' in input_str:
        return [t.strip() for t in input_str.split(' ') if t.strip()]
        
    # Longest prefix matching scan
    tokens = []
    i = 0
    n = len(input_str)
    # Sort terminals by length descending to match longest first
    sorted_terminals = sorted(terminals, key=len, reverse=True)
    
    while i < n:
        matched = False
        # Check against multi-character terminals first (e.g. id, num)
        for t in sorted_terminals:
            length = len(t)
            if input_str[i:i+length] == t:
                tokens.append(t)
                i += length
                matched = True
                break
        if not matched:
            # Check standard characters
            tokens.append(input_str[i])
            i += 1
            
    return tokens


def run_ll1_parser(grammar_dict, table_info, input_string):
    """
    Simulates LL(1) parsing on input_string.
    Returns:
    {
       'success': boolean,
       'steps': [...],
       'parse_tree_data': {nodes, edges},
       'leftmost_derivation': [strings],
       'rightmost_derivation': [strings],
       'error_message': string or None
    }
    """
    rules = grammar_dict['rules']
    non_terminals = grammar_dict['non_terminals']
    terminals = grammar_dict['terminals']
    start_symbol = grammar_dict['start_symbol']
    table = table_info['table']
    
    # Tokenize input
    tokens = tokenize_input(input_string, terminals)
    tokens_with_eof = tokens + ['$']
    
    # Initialize parse tree
    p_tree = ParseTree(start_symbol)
    
    # Stack stores tuples: (symbol, tree_node_id)
    # Start with S on stack
    stack = [('$', -1), (start_symbol, 0)]
    
    ip = 0
    step_idx = 0
    steps = []
    
    parsed_successfully = True
    error_message = None
    
    # Limit loops to prevent infinite loops on broken tables
    max_steps = 200
    
    while len(stack) > 0 and step_idx < max_steps:
        # State of stack before pop (for logging)
        # Format bottom to top
        stack_state = [item[0] for item in stack]
        stack_ids = [item[1] for item in stack]
        
        # Remaining input
        remaining_input = tokens_with_eof[ip:]
        current_token = tokens_with_eof[ip]
        
        top_symbol, top_node_id = stack.pop()
        
        step_log = {
            'step_number': step_idx + 1,
            'stack': list(stack_state),  # includes the top before popping
            'stack_ids': list(stack_ids),
            'remaining_input': list(remaining_input),
            'pointer_idx': ip,
            'production': '',
            'action': '',
            'active_node_id': top_node_id,
            'status': 'normal'  # 'normal', 'success', 'error'
        }
        
        if top_symbol == '$':
            if current_token == '$':
                step_log['action'] = "Accept! Input parsed successfully."
                step_log['status'] = 'success'
                steps.append(step_log)
                p_tree.mark_processed(top_node_id, step_idx)
                break
            else:
                step_log['action'] = f"Error: Stack is empty, but input remaining: '{current_token}'"
                step_log['status'] = 'error'
                step_log['error_type'] = 'stack_empty'
                step_log['suggestions'] = [
                    f"Ensure you did not omit closing parentheses or delimiters.",
                    f"Check if there are trailing characters like '{current_token}' in the input."
                ]
                steps.append(step_log)
                parsed_successfully = False
                error_message = f"Parser Error: Stack empty while input remains: '{current_token}'"
                break
                
        if top_symbol in terminals or top_symbol == '$':
            if top_symbol == current_token:
                step_log['action'] = f"Match terminal '{top_symbol}'"
                ip += 1
                p_tree.mark_processed(top_node_id, step_idx)
                steps.append(step_log)
            else:
                step_log['action'] = f"Error: Mismatched terminal. Expected '{top_symbol}', got '{current_token}'"
                step_log['status'] = 'error'
                step_log['error_type'] = 'mismatch'
                step_log['suggestions'] = [
                    f"Replace '{current_token}' with expected token '{top_symbol}'.",
                    f"Verify the syntax ordering of tokens at index {ip}."
                ]
                p_tree.mark_error(top_node_id, step_idx)
                steps.append(step_log)
                parsed_successfully = False
                error_message = f"Parser Error: Mismatched terminal. Expected '{top_symbol}', got '{current_token}'"
                break
        else:
            # Non-terminal
            # Look up table
            a = current_token
            # If the token is not a terminal and not $, it is an invalid/illegal token
            if a not in terminals and a != '$':
                step_log['action'] = f"Error: Illegal token '{a}' in input"
                step_log['status'] = 'error'
                step_log['error_type'] = 'illegal_token'
                step_log['suggestions'] = [
                    f"Remove '{a}' from your input.",
                    f"Check if '{a}' is defined in the grammar terminals list: {terminals}."
                ]
                p_tree.mark_error(top_node_id, step_idx)
                steps.append(step_log)
                parsed_successfully = False
                error_message = f"Parser Error: Illegal token '{a}'"
                break
                
            cell_rules = table.get(top_symbol, {}).get(a, [])
            if not cell_rules:
                step_log['action'] = f"Error: No production for '{top_symbol}' on lookahead '{a}'"
                step_log['status'] = 'error'
                step_log['error_type'] = 'syntax'
                step_log['suggestions'] = [
                    f"Verify if grammar allows '{top_symbol}' to derive leading expression starting with '{a}'.",
                    f"Is there a missing operator or operand near '{a}'?"
                ]
                p_tree.mark_error(top_node_id, step_idx)
                steps.append(step_log)
                parsed_successfully = False
                error_message = f"Parser Error: No production at Table[{top_symbol}][{a}]"
                break
                
            # If there's a conflict, just use the first production
            rule_idx = cell_rules[0]
            rule = rules[rule_idx]
            rhs = rule['rhs']
            
            prod_str = f"{rule['lhs']} -> {' '.join(rhs)}"
            step_log['production'] = prod_str
            step_log['action'] = f"Apply production {prod_str}"
            
            # Create parse tree children
            child_ids = p_tree.create_children(top_node_id, rhs, step_idx, non_terminals)
            p_tree.mark_processed(top_node_id, step_idx)
            
            # Push children in reverse order
            # Except epsilon (it doesn't go on parser stack, but exists in the parse tree)
            for j in range(len(rhs) - 1, -1, -1):
                sym = rhs[j]
                child_id = child_ids[j]
                if sym != 'ε':
                    stack.append((sym, child_id))
                    
            steps.append(step_log)
            
        step_idx += 1
        
    if step_idx >= max_steps:
        parsed_successfully = False
        error_message = "Parser halted: Maximum steps reached (possible infinite loop due to grammar/table issues)."
        
    # Top-down parser gives leftmost derivation directly. We can construct it by logging.
    leftmost_derivations = []
    if parsed_successfully:
        # We can construct leftmost derivation sentential forms from steps:
        # At step S, sentential form is: matched tokens + stack symbols
        for step in steps:
            if step['status'] != 'normal' and step['status'] != 'success':
                continue
            matched = tokens[:step['pointer_idx']]
            stack_syms = [s for s in step['stack'][1:] if s != '$']
            # Reverse stack_syms because they are stored bottom-to-top on stack list (top is last)
            stack_syms.reverse()
            sentential = matched + stack_syms
            sentential_clean = [s for s in sentential if s != 'ε']
            deriv_str = " ".join(sentential_clean)
            if not leftmost_derivations or leftmost_derivations[-1] != deriv_str:
                leftmost_derivations.append(deriv_str)
        # Add final output which is just the tokens
        final_str = " ".join(tokens)
        if not leftmost_derivations or leftmost_derivations[-1] != final_str:
            leftmost_derivations.append(final_str)

    # Compute Rightmost Derivation (from parse tree)
    rightmost_derivations = []
    if parsed_successfully:
        # Simple algorithm: start with root (S).
        # Repeatedly find rightmost non-terminal and replace it with its children in the completed tree.
        tree_nodes = p_tree.nodes
        
        # A helper. Sentential form is a list of node IDs.
        sentential_nodes = [0] # start with root
        
        def nodes_to_str(node_ids):
            tokens_list = []
            for nid in node_ids:
                node = tree_nodes[nid]
                if node.label != 'ε':
                    tokens_list.append(node.label)
            return " ".join(tokens_list)
            
        rightmost_derivations.append(nodes_to_str(sentential_nodes))
        
        has_nt = True
        limit = 100
        loops = 0
        while has_nt and loops < limit:
            loops += 1
            # Find rightmost non-terminal node indexing from right to left
            rt_nt_idx = -1
            for k in range(len(sentential_nodes) - 1, -1, -1):
                node = tree_nodes[sentential_nodes[k]]
                if node.type in ('nonterminal', 'root'):
                    rt_nt_idx = k
                    break
                    
            if rt_nt_idx == -1:
                has_nt = False
                break
                
            # Replace node with its children node IDs
            node_id = sentential_nodes[rt_nt_idx]
            node = tree_nodes[node_id]
            child_ids = [c.id for c in node.children]
            
            # Splice children in place of the node
            sentential_nodes = sentential_nodes[:rt_nt_idx] + child_ids + sentential_nodes[rt_nt_idx+1:]
            rightmost_derivations.append(nodes_to_str(sentential_nodes))
            
    return {
        'success': parsed_successfully,
        'steps': steps,
        'parse_tree_data': p_tree.get_vis_data(),
        'leftmost_derivation': leftmost_derivations,
        'rightmost_derivation': rightmost_derivations,
        'tokens': tokens,
        'error_message': error_message
    }

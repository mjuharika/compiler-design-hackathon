def compute_first_sets(grammar_dict):
    """
    Computes FIRST sets for all symbols in the grammar.
    Returns:
    {
       'first_sets': {symbol: set_of_terminals},
       'first_rules': {rule_index: set_of_terminals},
       'first_dependencies': [{'from': X, 'to': Y}]
    }
    """
    rules = grammar_dict['rules']
    non_terminals = grammar_dict['non_terminals']
    terminals = grammar_dict['terminals']
    
    first = {}
    # Init terminals
    for t in terminals:
        first[t] = {t}
    first['ε'] = {'ε'}
    
    # Init non-terminals
    for nt in non_terminals:
        first[nt] = set()
        
    first_dependencies = []
    
    # Run fixed point iteration
    changed = True
    while changed:
        changed = False
        for rule_idx, rule in enumerate(rules):
            lhs = rule['lhs']
            rhs = rule['rhs']
            
            # Compute FIRST of rhs
            rhs_first = set()
            all_epsilon = True
            
            for symbol in rhs:
                if symbol not in first:
                    # Treat unknown symbols as terminals
                    first[symbol] = {symbol}
                    
                symbol_first = first[symbol]
                
                # Add dependency for graph if symbol is a non-terminal
                if symbol in non_terminals:
                    dep = {'from': f"FIRST({symbol})", 'to': f"FIRST({lhs})"}
                    if dep not in first_dependencies:
                        first_dependencies.append(dep)
                
                rhs_first.update(symbol_first - {'ε'})
                if 'ε' not in symbol_first:
                    all_epsilon = False
                    break
                    
            if all_epsilon:
                rhs_first.add('ε')
                
            # Update lhs FIRST
            before_len = len(first[lhs])
            first[lhs].update(rhs_first)
            if len(first[lhs]) > before_len:
                changed = True
                
    # Prepare serializable output
    serialized_first = {nt: sorted(list(first[nt])) for nt in non_terminals}
    
    # Also calculate FIRST for each individual rule RHS (needed for building parsing table)
    rule_firsts = {}
    for idx, rule in enumerate(rules):
        rhs = rule['rhs']
        rhs_first = set()
        all_epsilon = True
        for symbol in rhs:
            symbol_first = first.get(symbol, {symbol})
            rhs_first.update(symbol_first - {'ε'})
            if 'ε' not in symbol_first:
                all_epsilon = False
                break
        if all_epsilon:
            rhs_first.add('ε')
        rule_firsts[idx] = list(rhs_first)
        
    return {
        'first_sets': serialized_first,
        'rule_firsts': rule_firsts,
        'dependencies': first_dependencies
    }


def compute_follow_sets(grammar_dict, first_sets):
    """
    Computes FOLLOW sets for all non-terminals.
    Returns:
    {
       'follow_sets': {nt: sorted_list_of_terminals},
       'dependencies': [{'from': X, 'to': Y}]
    }
    """
    rules = grammar_dict['rules']
    non_terminals = grammar_dict['non_terminals']
    start_symbol = grammar_dict['start_symbol']
    
    follow = {nt: set() for nt in non_terminals}
    if start_symbol:
        follow[start_symbol].add('$')
        
    follow_dependencies = []
    
    # Helper to get FIRST of a sequence of tokens from first_sets
    def get_sequence_first(sequence):
        seq_first = set()
        all_epsilon = True
        for symbol in sequence:
            if symbol == 'ε':
                continue
            if symbol in non_terminals:
                sym_first = set(first_sets[symbol])
            else:
                sym_first = {symbol}
                
            seq_first.update(sym_first - {'ε'})
            if 'ε' not in sym_first:
                all_epsilon = False
                break
        if all_epsilon:
            seq_first.add('ε')
        return seq_first

    # Fixed point iteration
    changed = True
    while changed:
        changed = False
        for rule in rules:
            lhs = rule['lhs']
            rhs = rule['rhs']
            
            for i, symbol in enumerate(rhs):
                if symbol in non_terminals:
                    # Look at rest of the string after symbol: rhs[i+1:]
                    rest = rhs[i+1:]
                    rest_first = get_sequence_first(rest)
                    
                    # 1. Add FIRST(rest) \ {ε} to FOLLOW(symbol)
                    before_len = len(follow[symbol])
                    follow[symbol].update(rest_first - {'ε'})
                    if len(follow[symbol]) > before_len:
                        changed = True
                        
                    # 2. If ε is in FIRST(rest) (or rest is empty), add FOLLOW(lhs) to FOLLOW(symbol)
                    if 'ε' in rest_first or not rest:
                        before_len = len(follow[symbol])
                        follow[symbol].update(follow[lhs])
                        if len(follow[symbol]) > before_len:
                            changed = True
                        
                        # Record dependency
                        dep = {'from': f"FOLLOW({lhs})", 'to': f"FOLLOW({symbol})"}
                        if lhs != symbol and dep not in follow_dependencies:
                            follow_dependencies.append(dep)
                            
    serialized_follow = {nt: sorted(list(follow[nt])) for nt in non_terminals}
    return {
        'follow_sets': serialized_follow,
        'dependencies': follow_dependencies
    }

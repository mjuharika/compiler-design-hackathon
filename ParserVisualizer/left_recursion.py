def get_new_non_terminal(name, existing_non_terminals):
    prime = name + "'"
    while prime in existing_non_terminals:
        prime += "'"
    return prime

def remove_immediate_left_recursion(grammar_dictionary):
    """
    Takes a dictionary representing the grammar:
    {
       'rules': [{'lhs': E, 'rhs': [...]}, ...],
       'non_terminals': [...],
       'terminals': [...],
       'start_symbol': ...
    }
    Detects and eliminates immediate left recursion.
    Returns:
    {
       'original_grammar': grammar_dictionary,
       'cleaned_rules': [{'lhs': ..., 'rhs': ...}],
       'steps': [{'non_terminal': ..., 'description': ..., 'removed': [...], 'added': [...]}, ...],
       'non_terminals': [...],
       'terminals': [...]
    }
    """
    rules = grammar_dictionary['rules']
    non_terminals = list(grammar_dictionary['non_terminals'])
    terminals = list(grammar_dictionary['terminals'])
    start_symbol = grammar_dictionary['start_symbol']
    
    # We will build new rules
    new_rules = []
    steps = []
    
    # Group rules by LHS
    lhs_rules = {}
    for rule in rules:
        lhs = rule['lhs']
        rhs = rule['rhs']
        if lhs not in lhs_rules:
            lhs_rules[lhs] = []
        lhs_rules[lhs].append(rhs)
        
    all_non_terminals = set(non_terminals)
    
    for nt in non_terminals:
        if nt not in lhs_rules:
            continue
            
        prods = lhs_rules[nt]
        left_recursive = []
        non_left_recursive = []
        
        for p in prods:
            if p and p[0] == nt:
                left_recursive.append(p[1:]) # alpha part
            else:
                non_left_recursive.append(p) # beta part
                
        if left_recursive:
            # We have immediate left recursion!
            new_nt = get_new_non_terminal(nt, all_non_terminals)
            all_non_terminals.add(new_nt)
            
            # If there are no non-left-recursive productions, we default toε
            if not non_left_recursive:
                non_left_recursive = [['ε']]
            elif len(non_left_recursive) == 1 and non_left_recursive[0] == ['ε']:
                pass
            else:
                # Epsilon might be in the list, we filter it out unless it's the only one
                non_left_recursive = [b for b in non_left_recursive if b != ['ε']]
                if not non_left_recursive:
                    non_left_recursive = [['ε']]
            
            removed_repr = [f"{nt} -> {' '.join(p)}" for p in prods]
            
            # New rules:
            # nt -> beta new_nt
            added_repr = []
            for beta in non_left_recursive:
                rhs_tokens = []
                if beta != ['ε']:
                    rhs_tokens.extend(beta)
                rhs_tokens.append(new_nt)
                new_rules.append({'lhs': nt, 'rhs': rhs_tokens})
                added_repr.append(f"{nt} -> {' '.join(rhs_tokens)}")
                
            # new_nt -> alpha new_nt | ε
            for alpha in left_recursive:
                rhs_tokens = []
                if alpha != ['ε'] and alpha:
                    rhs_tokens.extend(alpha)
                rhs_tokens.append(new_nt)
                new_rules.append({'lhs': new_nt, 'rhs': rhs_tokens})
                added_repr.append(f"{new_nt} -> {' '.join(rhs_tokens)}")
                
            new_rules.append({'lhs': new_nt, 'rhs': ['ε']})
            added_repr.append(f"{new_nt} -> ε")
            
            steps.append({
                'non_terminal': nt,
                'description': f"Immediate left recursion detected on '{nt}'. Introduced '{new_nt}' to resolve.",
                'removed': removed_repr,
                'added': added_repr
            })
        else:
            # No left recursion for this NT, copy existing rules
            for p in prods:
                new_rules.append({'lhs': nt, 'rhs': p})
                
    # Update non-terminals list in order of arrival
    updated_non_terminals = []
    for nt in non_terminals:
        updated_non_terminals.append(nt)
    for nt in all_non_terminals:
        if nt not in updated_non_terminals:
            updated_non_terminals.append(nt)
            
    return {
        'rules': new_rules,
        'non_terminals': updated_non_terminals,
        'terminals': terminals,
        'start_symbol': start_symbol,
        'steps': steps
    }

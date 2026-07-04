from left_recursion import get_new_non_terminal

def get_common_prefix(p1, p2):
    prefix = []
    min_len = min(len(p1), len(p2))
    for i in range(min_len):
        if p1[i] == p2[i] and p1[i] != 'ε':
            prefix.append(p1[i])
        else:
            break
    return prefix

def remove_left_factoring(grammar_dictionary):
    """
    Performs left factoring on the grammar.
    Returns:
    {
       'rules': ...,
       'non_terminals': ...,
       'terminals': ...,
       'start_symbol': ...,
       'steps': [{'non_terminal': ..., 'description': ..., 'removed': [...], 'added': [...]}]
    }
    """
    rules = [{'lhs': r['lhs'], 'rhs': list(r['rhs'])} for r in grammar_dictionary['rules']]
    non_terminals = list(grammar_dictionary['non_terminals'])
    terminals = list(grammar_dictionary['terminals'])
    start_symbol = grammar_dictionary['start_symbol']
    
    steps = []
    all_non_terminals = set(non_terminals)
    
    factoring_possible = True
    while factoring_possible:
        factoring_possible = False
        
        # Group rules by LHS
        lhs_rules = {}
        for r in rules:
            lhs = r['lhs']
            if lhs not in lhs_rules:
                lhs_rules[lhs] = []
            lhs_rules[lhs].append(r['rhs'])
            
        # Search for a non-terminal to factor
        for nt in list(lhs_rules.keys()):
            prods = lhs_rules[nt]
            if len(prods) < 2:
                continue
                
            best_prefix = []
            best_factored_indices = []
            
            # Find the best common prefix
            # We compare all pairs to find common prefix
            for i in range(len(prods)):
                for j in range(i + 1, len(prods)):
                    prefix = get_common_prefix(prods[i], prods[j])
                    if not prefix:
                        continue
                        
                    # Find all productions that start with this prefix
                    matching_indices = []
                    for idx, p in enumerate(prods):
                        if len(p) >= len(prefix) and p[:len(prefix)] == prefix:
                            matching_indices.append(idx)
                            
                    # Calculate savings: len(prefix) * (len(matches) - 1)
                    if len(matching_indices) >= 2:
                        savings = len(prefix) * (len(matching_indices) - 1)
                        best_savings = len(best_prefix) * (len(best_factored_indices) - 1) if best_prefix else -1
                        if savings > best_savings:
                            best_prefix = prefix
                            best_factored_indices = matching_indices
                            
            if best_prefix:
                factoring_possible = True
                new_nt = get_new_non_terminal(nt, all_non_terminals)
                all_non_terminals.add(new_nt)
                
                # Perform rewriting
                removed_rules = []
                added_rules = []
                
                # We split prods into factored and non-factored
                factored_prods = [prods[idx] for idx in best_factored_indices]
                non_factored_prods = [prods[idx] for idx in range(len(prods)) if idx not in best_factored_indices]
                
                removed_repr = [f"{nt} -> {' '.join(p)}" for p in factored_prods]
                
                # Create factored rules for new_nt
                new_nt_rules = []
                for p in factored_prods:
                    rem = p[len(best_prefix):]
                    if not rem:
                        rem = ['ε']
                    new_nt_rules.append({'lhs': new_nt, 'rhs': rem})
                    added_rules.append(f"{new_nt} -> {' '.join(rem)}")
                    
                # Create rules for original nt
                # nt -> prefix new_nt
                nt_new_rhs = list(best_prefix) + [new_nt]
                nt_rules_updated = [{'lhs': nt, 'rhs': nt_new_rhs}]
                for p in non_factored_prods:
                    nt_rules_updated.append({'lhs': nt, 'rhs': p})
                    
                added_rules.append(f"{nt} -> {' '.join(nt_new_rhs)}")
                
                steps.append({
                    'non_terminal': nt,
                    'description': f"Factored common prefix '{' '.join(best_prefix)}' from '{nt}'. Introduced '{new_nt}'.",
                    'removed': removed_repr,
                    'added': added_rules
                })
                
                # Rebuild all rules list
                # Remove old rules for nt, add nt_rules_updated and new_nt_rules
                rules = [r for r in rules if r['lhs'] != nt]
                for r in nt_rules_updated:
                    rules.append(r)
                for r in new_nt_rules:
                    rules.append(r)
                    
                break # Break out of inner loop to re-group and repeat (due to structural modifications)
                
    # Update non-terminals order
    updated_non_terminals = []
    for nt in grammar_dictionary['non_terminals']:
        updated_non_terminals.append(nt)
    for nt in all_non_terminals:
        if nt not in updated_non_terminals:
            updated_non_terminals.append(nt)
            
    return {
        'rules': rules,
        'non_terminals': updated_non_terminals,
        'terminals': terminals,
        'start_symbol': start_symbol,
        'steps': steps
    }

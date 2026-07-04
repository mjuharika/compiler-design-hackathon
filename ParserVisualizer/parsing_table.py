def build_parsing_table(grammar_dict, first_info, follow_info):
    """
    Builds the 2D LL(1) Parsing Table.
    
    Returns:
    {
       'table': { non_terminal: { terminal_or_$: [rule_indexes] } },
       'conflicts': [{'non_terminal': ..., 'terminal': ..., 'rules': [...]}, ...],
       'is_ll1': boolean
    }
    """
    rules = grammar_dict['rules']
    non_terminals = grammar_dict['non_terminals']
    terminals = grammar_dict['terminals']
    
    rule_firsts = first_info['rule_firsts']
    follow_sets = follow_info['follow_sets']
    
    terminals_plus = terminals + ['$']
    
    # Initialize the 2D table cell as empty list.
    # We map non_terminals -> terminals_plus -> list of rule indices
    table = {nt: {t: [] for t in terminals_plus} for nt in non_terminals}
    
    conflicts = []
    
    # Populate the table
    for idx, rule in enumerate(rules):
        lhs = rule['lhs']
        rhs = rule['rhs']
        
        # FIRST(rhs) for this rule
        # Since it is lists in JSON, converting it to set
        rhs_first = set(rule_firsts[idx]) 
        
        # 1. Put this rule in Table[lhs][a] for all a in FIRST(rhs) (excluding ε)
        for a in rhs_first - {'ε'}:
            if a in table[lhs]:
                table[lhs][a].append(idx)
                
        # 2. If ε is in FIRST(rhs), put this rule in Table[lhs][b] for all b in FOLLOW(lhs)
        if 'ε' in rhs_first:
            lhs_follow = follow_sets[lhs]
            for b in lhs_follow:
                if b in table[lhs]:
                    table[lhs][b].append(idx)
                    
    # Scan for conflicts
    for nt in non_terminals:
        for t in terminals_plus:
            if len(table[nt][t]) > 1:
                conflicts.append({
                    'non_terminal': nt,
                    'terminal': t,
                    'rules': [rules[i] for i in table[nt][t]],
                    'rule_indices': table[nt][t]
                })
                
    is_ll1 = len(conflicts) == 0
    
    return {
        'table': table,
        'conflicts': conflicts,
        'is_ll1': is_ll1
    }

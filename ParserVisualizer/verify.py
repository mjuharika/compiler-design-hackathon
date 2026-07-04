import sys
from grammar import Grammar
from left_recursion import remove_immediate_left_recursion
from left_factoring import remove_left_factoring
from first_follow import compute_first_sets, compute_follow_sets
from parsing_table import build_parsing_table
from parser import run_ll1_parser, tokenize_input

def run_tests():
    print("==================================================")
    print("           ParseVision Verification Lab           ")
    print("==================================================")
    
    # Test 1: Grammar Tokenizer check
    print("[1/6] Running Grammar Tokenizer Test...")
    expr = "E -> E + T | T\nT -> T * F | F\nF -> ( E ) | id"
    g = Grammar(expr)
    g_dict = g.to_dict()
    
    assert g.start_symbol == 'E', f"Start symbol error: {g.start_symbol}"
    assert 'E' in g.non_terminals, "Non-terminals missing E"
    assert '+' in g.terminals, "Terminals missing +"
    assert '*' in g.terminals, "Terminals missing *"
    assert 'id' in g.terminals, "Terminals missing id"
    print(" [OK] Tokenizer test passed.")
    
    # Test 2: Left Recursion elimination
    print("[2/6] Running Left Recursion Removal Test...")
    rec_res = remove_immediate_left_recursion(g_dict)
    cleaned_nonterminals = rec_res['non_terminals']
    assert "E'" in cleaned_nonterminals, "New non-terminal E' not introduced"
    assert "T'" in cleaned_nonterminals, "New non-terminal T' not introduced"
    
    # Ensure no rule is self-recursive on index 0
    for r in rec_res['rules']:
        assert r['lhs'] != r['rhs'][0], f"Left recursion remains in {r['lhs']} -> {r['rhs']}"
    print(" [OK] Left Recursion removal test passed.")
    
    # Test 3: Left Factoring prefix lookups
    print("[3/6] Running Left Factoring Test...")
    factoring_grammar_text = "S -> i E t S | i E t S e S | a\nE -> b"
    fg = Grammar(factoring_grammar_text)
    fg_dict = fg.to_dict()
    
    fact_res = remove_left_factoring(fg_dict)
    assert len(fact_res['rules']) > len(fg_dict['rules']), "Factoring rules count should have grown"
    assert any("'" in nt for nt in fact_res['non_terminals']), "New non-terminals should have been introduced"
    
    # Verify no common prefix remaining
    grouped = {}
    for r in fact_res['rules']:
        if r['lhs'] not in grouped:
            grouped[r['lhs']] = []
        grouped[r['lhs']].append(r['rhs'])
        
    for lhs, prods in grouped.items():
        first_tokens = [p[0] for p in prods if p and p[0] != 'ε']
        assert len(first_tokens) == len(set(first_tokens)), f"Unfactored prefix remains in {lhs}: {prods}"
    print(" [OK] Left Factoring test passed.")
    
    # Test 4: FIRST & FOLLOW sets calculation
    print("[4/6] Running FIRST & FOLLOW Calculation Test...")
    arith_factored = remove_left_factoring(rec_res)
    first_info = compute_first_sets(arith_factored)
    follow_info = compute_follow_sets(arith_factored, first_info['first_sets'])
    
    # E -> T E' -> FIRST(E) should be FIRST(T) = FIRST(F) = {'(', 'id'}
    first_E = first_info['first_sets']['E']
    assert '(' in first_E and 'id' in first_E, f"FIRST(E) incorrect: {first_E}"
    
    # FOLLOW(E) should contain {')', '$'}
    follow_E = follow_info['follow_sets']['E']
    assert ')' in follow_E and '$' in follow_E, f"FOLLOW(E) incorrect: {follow_E}"
    print(" [OK] FIRST & FOLLOW sets verification passed.")
    
    # Test 5: LL(1) Table construction
    print("[5/6] Running LL(1) Table Construction Test...")
    table_info = build_parsing_table(arith_factored, first_info, follow_info)
    assert table_info['is_ll1'], "Factored arithmetic grammar should be LL(1)"
    assert len(table_info['conflicts']) == 0, "Factored arithmetic grammar should not have table conflicts"
    
    # Non-LL(1) conflict check
    conflict_text = "S -> a A | a B\nA -> b\nB -> b"
    cg = Grammar(conflict_text)
    cg_table = build_parsing_table(cg.to_dict(), compute_first_sets(cg.to_dict()), compute_follow_sets(cg.to_dict(), compute_first_sets(cg.to_dict())['first_sets']))
    assert not cg_table['is_ll1'], "Grammar should report non-LL(1) state"
    assert len(cg_table['conflicts']) > 0, "Conflicts list should be non-empty"
    print(" [OK] Table construction and conflict checks passed.")
    
    # Test 6: Input Tokenizer + LL(1) Parser Simulation
    print("[6/6] Running Interactive String Parser Simulation Test...")
    # Tokens check
    toks = tokenize_input("id+id*id", arith_factored['terminals'])
    assert toks == ['id', '+', 'id', '*', 'id'], f"Tokenization mismatch: {toks}"
    
    # Parse check
    parse_result = run_ll1_parser(arith_factored, table_info, "id + id * id")
    assert parse_result['success'], f"Parser failed to parse valid string. Error: {parse_result.get('error_message')}"
    assert len(parse_result['steps']) > 0, "No steps recorded"
    assert len(parse_result['leftmost_derivation']) > 0, "No leftmost derivation sequence"
    assert len(parse_result['rightmost_derivation']) > 0, "No rightmost derivation sequence"
    
    # Broken parse check
    broken_result = run_ll1_parser(arith_factored, table_info, "id + * id")
    assert not broken_result['success'], "Parser should have failed on invalid string"
    assert any(step['status'] == 'error' for step in broken_result['steps']), "No step is flagged as error"
    print(" [OK] Parser string execution simulation passed successfully.")
    
    print("\n==================================================")
    print("        ALL VERIFICATION CHECKS PASSED SUCCESSFULLY  ")
    print("==================================================")

if __name__ == '__main__':
    run_tests()

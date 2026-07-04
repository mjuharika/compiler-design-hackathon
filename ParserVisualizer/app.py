import time
from flask import Flask, request, jsonify, render_template
from grammar import Grammar
from left_recursion import remove_immediate_left_recursion
from left_factoring import remove_left_factoring
from first_follow import compute_first_sets, compute_follow_sets
from parsing_table import build_parsing_table
from parser import run_ll1_parser
from graph_generator import (
    generate_grammar_dependency_graph,
    generate_first_follow_graph,
    generate_parser_flowchart,
    generate_pda_state_diagram
)
from utils import calculate_statistics

app = Flask(__name__, template_folder='templates', static_folder='static')

# Preconfigured grammar samples
GRAMMAR_SAMPLES = {
    'arithmetic': {
        'name': 'Arithmetic Expression (Left-Recursive)',
        'grammar': 'E -> E + T | T\nT -> T * F | F\nF -> ( E ) | id',
        'default_input': 'id + id * id'
    },
    'factoring': {
        'name': 'Conditional Statements (Needs Left Factoring)',
        'grammar': 'S -> i E t S | i E t S e S | a\nE -> b',
        'default_input': 'i b t a e a'
    },
    'simple_ll1': {
        'name': 'Simple LL(1) Grammar (with Epsilon)',
        'grammar': 'S -> A B\nA -> a | ε\nB -> b | c',
        'default_input': 'a c'
    },
    'conflicts': {
        'name': 'Non-LL(1) Grammar (Table Conflicts)',
        'grammar': 'S -> a A | a B\nA -> b\nB -> b',
        'default_input': 'a b'
    },
    'invalid': {
        'name': 'Invalid/Incomplete Grammar (Error Demo)',
        'grammar': 'E -> +',
        'default_input': '+'
    }
}

def analyze_grammar_pipeline(grammar_text):
    """
    Applies the full compiler grammar pipeline:
    1. Parse Grammar -> 2. Remove Left Recursion -> 3. Apply Left Factoring ->
    4. Compute FIRST/FOLLOW -> 5. Build Parsing Table -> 6. Generate Graph Structures.
    """
    # Parse original
    original_grammar = Grammar(grammar_text)
    original_dict = original_grammar.to_dict()
    
    # Left Recursion Elimination
    rec_result = remove_immediate_left_recursion(original_dict)
    
    # Left Factoring Elimination
    fact_result = remove_left_factoring(rec_result)
    
    # Compute FIRST & FOLLOW on final factored grammar
    first_info = compute_first_sets(fact_result)
    follow_info = compute_follow_sets(fact_result, first_info['first_sets'])
    
    # Build Parsing Table
    table_info = build_parsing_table(fact_result, first_info, follow_info)
    
    # Generate Visual Graphs
    grammar_graph = generate_grammar_dependency_graph(fact_result)
    first_follow_graph = generate_first_follow_graph(first_info, follow_info, fact_result)
    flowchart_graph = generate_parser_flowchart()
    state_graph = generate_pda_state_diagram()
    
    return {
        'original': original_dict,
        'left_recursion': rec_result,
        'factored': fact_result,
        'first': first_info,
        'follow': follow_info,
        'table': table_info,
        'graphs': {
            'grammar': grammar_graph,
            'first_follow': first_follow_graph,
            'flowchart': flowchart_graph,
            'state_diagram': state_graph
        }
    }


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/samples', methods=['GET'])
def get_samples():
    return jsonify(GRAMMAR_SAMPLES)


@app.route('/api/analyze', methods=['POST'])
def analyze():
    data = request.get_json() or {}
    grammar_text = data.get('grammar', '')
    
    if not grammar_text.strip():
        return jsonify({'error': 'Grammar input cannot be empty'}), 400
        
    try:
        t_start = time.perf_counter()
        pipeline = analyze_grammar_pipeline(grammar_text)
        t_end = time.perf_counter()
        
        stats = calculate_statistics(
            pipeline['factored'],
            pipeline['first'],
            pipeline['follow'],
            exec_time=t_end - t_start
        )
        
        pipeline['stats'] = stats
        return jsonify(pipeline)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f"Failed to analyze grammar: {str(e)}"}), 500


@app.route('/api/parse', methods=['POST'])
def parse():
    data = request.get_json() or {}
    grammar_text = data.get('grammar', '')
    input_string = data.get('input_string', '')
    
    if not grammar_text.strip():
        return jsonify({'error': 'Grammar cannot be empty.'}), 400
        
    try:
        # Run pipeline to get updated factored grammar and parsing table
        pipeline = analyze_grammar_pipeline(grammar_text)
        factored_grammar = pipeline['factored']
        table_info = pipeline['table']
        
        # Execute LL(1) string parser simulation
        t_start = time.perf_counter()
        parser_info = run_ll1_parser(factored_grammar, table_info, input_string)
        t_end = time.perf_counter()
        
        # Calculate stats with parse information
        stats = calculate_statistics(
            factored_grammar,
            pipeline['first'],
            pipeline['follow'],
            parse_results=parser_info,
            exec_time=t_end - t_start
        )
        
        response = {
            'parser_success': parser_info['success'],
            'steps': parser_info['steps'],
            'parse_tree': parser_info['parse_tree_data'],
            'leftmost_derivation': parser_info['leftmost_derivation'],
            'rightmost_derivation': parser_info['rightmost_derivation'],
            'tokens': parser_info['tokens'],
            'error_message': parser_info['error_message'],
            'stats': stats
        }
        
        return jsonify(response)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f"Failed to parse input: {str(e)}"}), 500


if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)
